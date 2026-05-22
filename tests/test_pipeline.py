import os
import sys
import unittest

import pandas as pd
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_generator import TreasuryDataGenerator
from etl_pipeline   import ETLPipeline
from database       import TreasuryDB
from analyzer       import TreasuryAnalyzer
from config         import ENTITIES


class TestDataGenerator(unittest.TestCase):

    def setUp(self):
        self.gen = TreasuryDataGenerator(seed=0)

    def test_cash_positions_not_empty(self):
        df = self.gen.generate_cash_positions()
        self.assertFalse(df.empty)

    def test_all_entities_present(self):
        df = self.gen.generate_cash_positions()
        for entity in ENTITIES:
            self.assertIn(entity, df["entity"].values)

    def test_no_nulls_in_key_columns(self):
        df = self.gen.generate_cash_positions()
        for col in ["date", "entity", "currency", "amount_usd"]:
            self.assertEqual(df[col].isna().sum(), 0)

    def test_positive_balances(self):
        df = self.gen.generate_cash_positions()
        self.assertTrue((df["amount_usd"] > 0).all())

    def test_fx_transaction_types_valid(self):
        df = self.gen.generate_fx_transactions()
        self.assertTrue(set(df["transaction_type"]).issubset({"SPOT", "FORWARD", "SWAP"}))

    def test_instrument_count(self):
        df = self.gen.generate_treasury_instruments()
        self.assertEqual(len(df), 60)

    def test_instrument_status_values(self):
        df = self.gen.generate_treasury_instruments()
        self.assertTrue(set(df["status"]).issubset({"ACTIVE", "MATURED"}))


class TestETLValidation(unittest.TestCase):

    def setUp(self):
        self.db  = TreasuryDB(":memory:").connect()
        self.etl = ETLPipeline(self.db)

    def tearDown(self):
        self.db.close()

    def _good_df(self):
        return pd.DataFrame({
            "date":         ["2024-01-01", "2024-01-02"],
            "entity":       ["AMEX_US",    "AMEX_UK"],
            "currency":     ["USD",        "GBP"],
            "amount_local": [500.0,        118.0],
            "amount_usd":   [500.0,        150.0],
            "balance_type": ["OPERATING",  "POOLED"],
        })

    def test_valid_rows_pass(self):
        valid, rejected = self.etl.validate(self._good_df(), "cash_positions")
        self.assertEqual(len(valid),    2)
        self.assertEqual(len(rejected), 0)

    def test_null_entity_rejected(self):
        df = self._good_df()
        df.loc[0, "entity"] = None
        _, rejected = self.etl.validate(df, "cash_positions")
        self.assertEqual(len(rejected), 1)

    def test_invalid_entity_rejected(self):
        df = self._good_df()
        df.loc[0, "entity"] = "AMEX_FAKE"
        _, rejected = self.etl.validate(df, "cash_positions")
        self.assertEqual(len(rejected), 1)

    def test_negative_amount_rejected(self):
        df = self._good_df()
        df.loc[0, "amount_usd"] = -100.0
        _, rejected = self.etl.validate(df, "cash_positions")
        self.assertEqual(len(rejected), 1)

    def test_missing_column_raises(self):
        df = self._good_df().drop(columns=["currency"])
        with self.assertRaises(ValueError):
            self.etl.validate(df, "cash_positions")


class TestETLTransform(unittest.TestCase):

    def setUp(self):
        self.db  = TreasuryDB(":memory:").connect()
        self.etl = ETLPipeline(self.db)

    def tearDown(self):
        self.db.close()

    def test_time_columns_added(self):
        df = pd.DataFrame({
            "date":         ["2024-03-15", "2024-03-18"],
            "entity":       ["AMEX_US",    "AMEX_US"],
            "currency":     ["USD",        "USD"],
            "amount_local": [500.0,        510.0],
            "amount_usd":   [500.0,        510.0],
            "balance_type": ["OPERATING",  "OPERATING"],
        })
        out = self.etl.transform_cash_positions(df)
        for col in ["year", "month", "quarter"]:
            self.assertIn(col, out.columns)

    def test_daily_delta_computed(self):
        df = pd.DataFrame({
            "date":         ["2024-01-02", "2024-01-03"],
            "entity":       ["AMEX_US",    "AMEX_US"],
            "currency":     ["USD",        "USD"],
            "amount_local": [500.0,        520.0],
            "amount_usd":   [500.0,        520.0],
            "balance_type": ["OPERATING",  "OPERATING"],
        })
        out   = self.etl.transform_cash_positions(df)
        delta = out[out["amount_usd"] == 520.0]["daily_delta_usd"].values[0]
        self.assertAlmostEqual(float(delta), 20.0, places=1)


class TestAnalyzer(unittest.TestCase):

    def setUp(self):
        self.db = TreasuryDB(":memory:").connect()
        dates   = pd.bdate_range("2024-01-01", periods=60)
        np.random.seed(1)
        records = []
        for entity in ["AMEX_US", "AMEX_UK"]:
            bal = 500.0
            for dt in dates:
                bal += np.random.normal(0, 10)
                bal  = max(bal, 100.0)
                records.append({
                    "date": str(dt.date()), "entity": entity,
                    "currency": "USD", "amount_local": bal, "amount_usd": bal,
                    "balance_type": "OPERATING",
                    "year": dt.year, "month": dt.month, "quarter": dt.quarter,
                    "daily_delta_usd": np.random.normal(0, 10),
                })
        pd.DataFrame(records).to_sql("cash_positions", self.db.conn, if_exists="replace", index=False)
        self.db.conn.commit()
        self.analyzer = TreasuryAnalyzer(self.db)

    def tearDown(self):
        self.db.close()

    def test_monthly_summary_not_empty(self):
        result = self.analyzer.monthly_summary()
        self.assertFalse(result.empty)

    def test_anomaly_report_has_correct_columns(self):
        result = self.analyzer.anomaly_report()
        for col in ["date", "entity", "z_score"]:
            self.assertIn(col, result.columns)

    def test_zscore_column_present(self):
        df     = self.analyzer.load_cash_positions()
        result = self.analyzer.detect_anomalies(df)
        self.assertIn("z_score",    result.columns)
        self.assertIn("is_anomaly", result.columns)


if __name__ == "__main__":
    unittest.main(verbosity=2)
