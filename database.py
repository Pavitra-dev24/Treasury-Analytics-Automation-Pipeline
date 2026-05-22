import os
import sqlite3

import pandas as pd

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DB_PATH, SQL_DIR


class TreasuryDB:

    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self.conn    = None

    def connect(self):
        self.conn = sqlite3.connect(self.db_path)
        return self

    def close(self):
        if self.conn:
            self.conn.close()

    def __enter__(self):
        return self.connect()

    def __exit__(self, *_):
        self.close()

    def create_schema(self):
        schema_path = os.path.join(SQL_DIR, "schema.sql")
        with open(schema_path) as f:
            self.conn.executescript(f.read())
        self.conn.commit()

    def insert_dataframe(self, df, table, if_exists="replace"):
        df.to_sql(table, self.conn, if_exists=if_exists, index=False)
        self.conn.commit()

    def query(self, sql, params=()):
        return pd.read_sql_query(sql, self.conn, params=params)

    def monthly_cash_summary(self):
        sql = """
        WITH monthly AS (
            SELECT
                entity,
                strftime('%Y-%m', date)   AS year_month,
                ROUND(AVG(amount_usd), 2) AS avg_balance_usd,
                ROUND(MAX(amount_usd), 2) AS max_balance_usd,
                ROUND(MIN(amount_usd), 2) AS min_balance_usd
            FROM cash_positions
            GROUP BY entity, year_month
        )
        SELECT
            *,
            LAG(avg_balance_usd) OVER (
                PARTITION BY entity ORDER BY year_month
            ) AS prior_month_avg,
            ROUND(
                (avg_balance_usd - LAG(avg_balance_usd) OVER (
                    PARTITION BY entity ORDER BY year_month
                )) * 100.0 / NULLIF(LAG(avg_balance_usd) OVER (
                    PARTITION BY entity ORDER BY year_month
                ), 0), 2
            ) AS mom_variance_pct
        FROM monthly
        ORDER BY entity, year_month;
        """
        return self.query(sql)

    def fx_exposure_by_currency(self):
        sql = """
        SELECT
            buy_currency,
            transaction_type,
            COUNT(*)                        AS trade_count,
            ROUND(SUM(amount_usd) / 1e6, 2) AS total_volume_usd_m
        FROM fx_transactions
        GROUP BY buy_currency, transaction_type
        ORDER BY total_volume_usd_m DESC;
        """
        return self.query(sql)

    def anomaly_candidates(self, z_threshold=2.5):
        sql = """
        WITH stats AS (
            SELECT
                entity,
                AVG(daily_delta_usd)  AS mean_delta,
                SQRT(AVG(daily_delta_usd * daily_delta_usd)
                     - AVG(daily_delta_usd) * AVG(daily_delta_usd)) AS std_delta
            FROM cash_positions
            WHERE daily_delta_usd IS NOT NULL
            GROUP BY entity
        )
        SELECT
            cp.date,
            cp.entity,
            ROUND(cp.amount_usd, 2)      AS amount_usd,
            ROUND(cp.daily_delta_usd, 2) AS daily_delta_usd,
            ROUND(ABS(cp.daily_delta_usd - s.mean_delta)
                  / NULLIF(s.std_delta, 0), 3) AS z_score
        FROM cash_positions cp
        JOIN stats s ON cp.entity = s.entity
        WHERE cp.daily_delta_usd IS NOT NULL
          AND ABS(cp.daily_delta_usd - s.mean_delta)
              / NULLIF(s.std_delta, 0) > :z
        ORDER BY z_score DESC;
        """
        return pd.read_sql_query(sql, self.conn, params={"z": z_threshold})
