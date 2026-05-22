PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS cash_positions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    date              TEXT    NOT NULL,
    entity            TEXT    NOT NULL,
    currency          TEXT    NOT NULL,
    amount_local      REAL    NOT NULL,
    amount_usd        REAL    NOT NULL,
    balance_type      TEXT    NOT NULL CHECK (balance_type IN ('OPERATING', 'POOLED')),
    year              INTEGER,
    month             INTEGER,
    quarter           INTEGER,
    daily_delta_usd   REAL
);

CREATE INDEX IF NOT EXISTS idx_cp_entity_date ON cash_positions (entity, date);

CREATE TABLE IF NOT EXISTS fx_transactions (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    txn_id            TEXT    NOT NULL UNIQUE,
    date              TEXT    NOT NULL,
    entity            TEXT    NOT NULL,
    buy_currency      TEXT    NOT NULL,
    sell_currency     TEXT    NOT NULL,
    amount_usd        REAL    NOT NULL,
    fx_rate           REAL    NOT NULL,
    transaction_type  TEXT    NOT NULL CHECK (transaction_type IN ('SPOT', 'FORWARD', 'SWAP')),
    settlement_date   TEXT    NOT NULL,
    year              INTEGER,
    month             INTEGER,
    quarter           INTEGER
);

CREATE INDEX IF NOT EXISTS idx_fx_entity ON fx_transactions (entity, date);

CREATE TABLE IF NOT EXISTS treasury_instruments (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    instrument_id        TEXT    NOT NULL UNIQUE,
    instrument_type      TEXT    NOT NULL CHECK (instrument_type IN (
                             'MONEY_MARKET_FUND', 'CERTIFICATE_OF_DEPOSIT',
                             'TREASURY_BILL', 'COMMERCIAL_PAPER')),
    entity               TEXT    NOT NULL,
    principal_usd        REAL    NOT NULL,
    issue_date           TEXT    NOT NULL,
    maturity_date        TEXT    NOT NULL,
    tenor_days           INTEGER NOT NULL,
    yield_rate_pct       REAL    NOT NULL,
    status               TEXT    NOT NULL CHECK (status IN ('ACTIVE', 'MATURED')),
    days_to_maturity     INTEGER,
    accrued_interest_usd REAL
);
