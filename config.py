import os
from datetime import datetime

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
DATA_DIR      = os.path.join(BASE_DIR, "data")
RAW_DATA_DIR  = os.path.join(DATA_DIR, "raw")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")
REPORTS_DIR   = os.path.join(BASE_DIR, "reports")
DB_PATH       = os.path.join(DATA_DIR, "treasury.db")
SQL_DIR       = os.path.join(BASE_DIR, "sql")

for _d in [DATA_DIR, RAW_DATA_DIR, PROCESSED_DIR, REPORTS_DIR]:
    os.makedirs(_d, exist_ok=True)

SIMULATION_START = datetime(2024, 1, 1)
SIMULATION_DAYS  = 260

ENTITIES = ["AMEX_US", "AMEX_UK", "AMEX_IN", "AMEX_AU", "AMEX_EU"]

ENTITY_CURRENCY = {
    "AMEX_US": "USD",
    "AMEX_UK": "GBP",
    "AMEX_IN": "INR",
    "AMEX_AU": "AUD",
    "AMEX_EU": "EUR",
}

CURRENCIES = list(ENTITY_CURRENCY.values())

FX_RATES = {
    "USD": 1.0000,
    "GBP": 1.2700,
    "INR": 0.0120,
    "AUD": 0.6500,
    "EUR": 1.0800,
}

BASE_BALANCES_USD_M = {
    "AMEX_US": 500.0,
    "AMEX_UK": 150.0,
    "AMEX_IN":  80.0,
    "AMEX_AU": 120.0,
    "AMEX_EU": 200.0,
}

ANOMALY_Z_THRESHOLD = 2.5
VARIANCE_ALERT_PCT  = 10.0
REPORT_TITLE        = "Treasury Analytics and Reporting Automation"
