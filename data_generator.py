import os
import random
from datetime import timedelta

import numpy as np
import pandas as pd

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (
    ENTITIES, ENTITY_CURRENCY, CURRENCIES, FX_RATES,
    BASE_BALANCES_USD_M, RAW_DATA_DIR, SIMULATION_START, SIMULATION_DAYS,
)


class TreasuryDataGenerator:

    def __init__(self, seed=42):
        np.random.seed(seed)
        random.seed(seed)
        self.bdays = pd.bdate_range(start=SIMULATION_START, periods=SIMULATION_DAYS)

    def generate_cash_positions(self):
        records = []
        for entity in ENTITIES:
            ccy     = ENTITY_CURRENCY[entity]
            fx      = FX_RATES[ccy]
            base    = BASE_BALANCES_USD_M[entity]
            bal     = base

            for dt in self.bdays:
                noise = np.random.normal(0.0, base * 0.025)
                if dt.dayofweek == 4:
                    noise += base * 0.012
                if random.random() < 0.012:
                    noise *= random.choice([-5, 6, 7])
                bal = max(bal + noise, base * 0.25)

                records.append({
                    "date":         str(dt.date()),
                    "entity":       entity,
                    "currency":     ccy,
                    "amount_local": round(bal / fx, 2),
                    "amount_usd":   round(bal, 2),
                    "balance_type": "OPERATING" if entity == "AMEX_US" else "POOLED",
                })

        return pd.DataFrame(records)

    def generate_fx_transactions(self):
        records = []
        txn_id  = 1

        for entity in ENTITIES:
            home    = ENTITY_CURRENCY[entity]
            others  = [c for c in CURRENCIES if c != home]

            for dt in self.bdays:
                if random.random() > 0.25:
                    continue
                buy    = random.choice(others)
                rate   = (FX_RATES[buy] / FX_RATES[home]) * random.uniform(0.997, 1.003)
                records.append({
                    "txn_id":           f"FX{txn_id:05d}",
                    "date":             str(dt.date()),
                    "entity":           entity,
                    "buy_currency":     buy,
                    "sell_currency":    home,
                    "amount_usd":       round(random.uniform(1.0, 50.0) * 1e6, 2),
                    "fx_rate":          round(rate, 6),
                    "transaction_type": random.choice(["SPOT", "FORWARD", "SWAP"]),
                    "settlement_date":  str((dt + timedelta(days=2)).date()),
                })
                txn_id += 1

        return pd.DataFrame(records)

    def generate_treasury_instruments(self):
        records = []
        start   = self.bdays[0].date()
        today   = self.bdays[-1].date()

        for i in range(60):
            entity   = random.choice(ENTITIES)
            issue    = start + timedelta(days=random.randint(0, 260))
            tenor    = random.choice([30, 60, 90, 180, 270, 365])
            maturity = issue + timedelta(days=tenor)
            records.append({
                "instrument_id":   f"INST{i+1:04d}",
                "instrument_type": random.choice([
                    "MONEY_MARKET_FUND", "CERTIFICATE_OF_DEPOSIT",
                    "TREASURY_BILL",     "COMMERCIAL_PAPER",
                ]),
                "entity":          entity,
                "principal_usd":   round(random.uniform(5.0, 100.0) * 1e6, 2),
                "issue_date":      str(issue),
                "maturity_date":   str(maturity),
                "tenor_days":      tenor,
                "yield_rate_pct":  round(random.uniform(3.5, 6.5), 4),
                "status":          "MATURED" if maturity <= today else "ACTIVE",
            })

        return pd.DataFrame(records)

    def save_raw_data(self):
        datasets = {
            "cash_positions":       self.generate_cash_positions(),
            "fx_transactions":      self.generate_fx_transactions(),
            "treasury_instruments": self.generate_treasury_instruments(),
        }
        paths = {}
        for name, df in datasets.items():
            path        = os.path.join(RAW_DATA_DIR, f"{name}.csv")
            df.to_csv(path, index=False)
            paths[name] = path
        return paths
