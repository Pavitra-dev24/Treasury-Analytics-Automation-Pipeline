import os
import logging

import pandas as pd

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import RAW_DATA_DIR, PROCESSED_DIR, ENTITIES, CURRENCIES
from database import TreasuryDB

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {
    "cash_positions":       ["date", "entity", "currency", "amount_local", "amount_usd", "balance_type"],
    "fx_transactions":      ["txn_id", "date", "entity", "buy_currency", "sell_currency", "amount_usd", "fx_rate", "transaction_type", "settlement_date"],
    "treasury_instruments": ["instrument_id", "instrument_type", "entity", "principal_usd", "issue_date", "maturity_date", "tenor_days", "yield_rate_pct", "status"],
}


class ETLPipeline:

    def __init__(self, db):
        self.db      = db
        self.summary = {}

    def extract(self, table_name):
        path = os.path.join(RAW_DATA_DIR, f"{table_name}.csv")
        df   = pd.read_csv(path)
        logger.info("[EXTRACT]   %s  (%d rows)", table_name, len(df))
        return df

    def validate(self, df, table_name):
        required = REQUIRED_COLUMNS.get(table_name, [])
        missing  = [c for c in required if c not in df.columns]
        if missing:
            raise ValueError(f"{table_name}: missing columns {missing}")

        reject_mask = df[required].isna().any(axis=1)

        if table_name == "cash_positions":
            reject_mask |= pd.to_numeric(df["amount_usd"], errors="coerce").lt(0)
            reject_mask |= ~df["entity"].isin(ENTITIES)

        if table_name == "fx_transactions":
            reject_mask |= pd.to_numeric(df["amount_usd"], errors="coerce").lt(0)
            reject_mask |= ~df["entity"].isin(ENTITIES)

        valid_df    = df[~reject_mask].copy()
        rejected_df = df[reject_mask].copy()

        if len(rejected_df) > 0:
            out = os.path.join(PROCESSED_DIR, f"rejected_{table_name}.csv")
            rejected_df.to_csv(out, index=False)
            logger.warning("[VALIDATE]  %s  %d rows rejected", table_name, len(rejected_df))
        else:
            logger.info("[VALIDATE]  %s  all rows passed", table_name)

        return valid_df, rejected_df

    def transform_cash_positions(self, df):
        df = df.copy()
        df["date"]    = pd.to_datetime(df["date"])
        df["year"]    = df["date"].dt.year
        df["month"]   = df["date"].dt.month
        df["quarter"] = df["date"].dt.quarter
        df["date"]    = df["date"].dt.date.astype(str)
        df = df.sort_values(["entity", "date"]).reset_index(drop=True)
        df["daily_delta_usd"] = df.groupby("entity")["amount_usd"].diff().round(2)
        logger.info("[TRANSFORM] cash_positions  (%d rows)", len(df))
        return df

    def transform_fx_transactions(self, df):
        df = df.copy()
        df["date"]            = pd.to_datetime(df["date"])
        df["year"]            = df["date"].dt.year
        df["month"]           = df["date"].dt.month
        df["quarter"]         = df["date"].dt.quarter
        df["date"]            = df["date"].dt.date.astype(str)
        df["settlement_date"] = pd.to_datetime(df["settlement_date"]).dt.date.astype(str)
        df = df.drop_duplicates(subset="txn_id")
        logger.info("[TRANSFORM] fx_transactions  (%d rows)", len(df))
        return df

    def transform_treasury_instruments(self, df):
        df = df.copy()
        df["issue_date"]    = pd.to_datetime(df["issue_date"])
        df["maturity_date"] = pd.to_datetime(df["maturity_date"])
        df["days_to_maturity"] = (
            (df["maturity_date"] - pd.Timestamp.today()).dt.days.clip(lower=0)
        )
        df["accrued_interest_usd"] = (
            df["principal_usd"] * (df["yield_rate_pct"] / 100) * (df["tenor_days"] / 365)
        ).round(2)
        df["issue_date"]    = df["issue_date"].dt.date.astype(str)
        df["maturity_date"] = df["maturity_date"].dt.date.astype(str)
        logger.info("[TRANSFORM] treasury_instruments  (%d rows)", len(df))
        return df

    def load(self, df, table_name):
        self.db.insert_dataframe(df, table_name)
        logger.info("[LOAD]      %s  (%d rows)", table_name, len(df))

    def run(self):
        steps = {
            "cash_positions":       self.transform_cash_positions,
            "fx_transactions":      self.transform_fx_transactions,
            "treasury_instruments": self.transform_treasury_instruments,
        }
        for table, transform_fn in steps.items():
            raw              = self.extract(table)
            valid, rejected  = self.validate(raw, table)
            clean            = transform_fn(valid)
            self.load(clean, table)
            self.summary[table] = {
                "extracted": len(raw),
                "rejected":  len(rejected),
                "loaded":    len(clean),
            }
        logger.info("[ETL DONE]  %s", self.summary)
