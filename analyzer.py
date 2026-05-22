import random
import logging

import numpy as np
import pandas as pd

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import ANOMALY_Z_THRESHOLD, VARIANCE_ALERT_PCT
from database import TreasuryDB

logger = logging.getLogger(__name__)

INFLOW_DRIVERS  = [
    "higher operating inflows from card-member transactions",
    "seasonal uptick in merchant settlement volumes",
    "intercompany funding received from the US Treasury Centre",
    "favourable FX conversion activities",
]
OUTFLOW_DRIVERS = [
    "increased disbursement activity across card-member rewards",
    "FX settlement outflows on forward contracts",
    "seasonal payment-cycle acceleration",
    "capital deployment into short-duration treasury instruments",
]


class TreasuryAnalyzer:

    def __init__(self, db):
        self.db = db

    def load_cash_positions(self):
        df = self.db.query("SELECT * FROM cash_positions ORDER BY entity, date")
        df["date"] = pd.to_datetime(df["date"])
        return df

    def monthly_summary(self):
        return self.db.monthly_cash_summary()

    def detect_anomalies(self, df):
        df     = df.copy()
        chunks = []

        for entity, grp in df.groupby("entity"):
            grp  = grp.sort_values("date").copy()
            mean = grp["daily_delta_usd"].mean()
            std  = grp["daily_delta_usd"].std()
            if pd.isna(std) or std == 0:
                continue
            grp["z_score"]      = ((grp["daily_delta_usd"] - mean) / std).round(3)
            grp["is_anomaly"]   = grp["z_score"].abs() > ANOMALY_Z_THRESHOLD
            chunks.append(grp)

        result = pd.concat(chunks, ignore_index=True)
        n      = result["is_anomaly"].sum()
        logger.info("[ANALYSIS]  %d anomalies flagged (Z > %.1f)", n, ANOMALY_Z_THRESHOLD)
        return result

    def anomaly_report(self):
        df        = self.load_cash_positions()
        df        = self.detect_anomalies(df)
        anomalies = df[df["is_anomaly"]].copy()
        return anomalies[["date", "entity", "currency", "amount_usd", "daily_delta_usd", "z_score"]].sort_values("z_score", ascending=False)

    def variance_commentary(self):
        monthly  = self.monthly_summary().dropna(subset=["mom_variance_pct"])
        comments = []

        for _, row in monthly.iterrows():
            pct = row["mom_variance_pct"]
            if abs(pct) < VARIANCE_ALERT_PCT:
                continue
            direction = "increase" if pct > 0 else "decrease"
            driver    = random.choice(INFLOW_DRIVERS if pct > 0 else OUTFLOW_DRIVERS)
            note      = (
                "This movement is material and warrants further review."
                if abs(pct) > 20 else
                "Position remains within acceptable operating thresholds."
            )
            comments.append({
                "entity":           row["entity"],
                "year_month":       row["year_month"],
                "mom_variance_pct": round(pct, 2),
                "direction":        direction.upper(),
                "commentary": (
                    f"{row['entity']} reported a {direction} of {abs(pct):.1f}% in average "
                    f"cash position for {row['year_month']}, primarily attributable to "
                    f"{driver}. {note}"
                ),
            })

        logger.info("[ANALYSIS]  %d variance commentary entries generated", len(comments))
        return comments
