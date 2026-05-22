# Treasury Analytics and Reporting Automation Pipeline

A Python-based end-to-end data pipeline that simulates treasury analytics and
reporting workflows for a multinational finance function. Built to demonstrate
skills in ETL automation, SQL, financial data analysis, anomaly detection, and
automated report generation.

---

## Overview

The pipeline processes daily cash positions, FX transactions, and treasury
instruments across five simulated global entities (US, UK, India, Australia,
Europe). It runs fully automated from raw data generation through to a
formatted Excel report and charts, with no manual steps required.

---

## Tech Stack

- Python 3.10+
- pandas and NumPy - data wrangling and analysis
- SQLite - structured data repository and SQL querying
- matplotlib - data visualisation
- openpyxl - Excel report generation
- unittest and pytest - automated testing

No paid tools, no cloud accounts, no API keys required.

---

## Features

**ETL Pipeline**
Covers all four stages: Extract (CSV to DataFrame), Validate (schema checks and
business rules), Transform (derived fields, deduplication, type casting), and
Load (bulk insert into SQLite). Rejected rows are written to an audit file.

**SQL-Powered Analytics**
The SQLite repository is queried using window functions (LAG, ROW_NUMBER),
CTEs, and multi-level aggregations to produce monthly summaries, Z-score
anomaly screening, cumulative FX exposure, and an instrument maturity ladder.

**Anomaly Detection**
Z-score analysis flags daily cash movements that deviate beyond 2.5 standard
deviations from each entity's own historical mean. Results are surfaced in both
the anomaly chart and the Excel report.

**Automated Variance Commentary**
For any month where the MoM balance change exceeds a configurable threshold
(default 10%), the pipeline auto-generates analyst-style narrative commentary
covering direction, magnitude, and a plausible driver. This directly automates
the variance commentary step in a standard monthly reporting pack.

**Data Visualisation**
Three charts are saved as PNG files, compatible with Power BI and Tableau via
direct import.

- Monthly average cash balance trend per entity
- FX transaction volume by currency and type
- Daily cash movement scatter with anomalies highlighted

**Excel Report**
A formatted, multi-sheet workbook is generated automatically on every run.

- Cover - report metadata
- Monthly Cash Flow - MoM variance table with colour-coded cells
- FX Analysis - transaction volume breakdown
- Anomaly Log - all flagged observations with Z-scores
- Variance Commentary - auto-generated analyst narrative

---

## Project Structure

```
treasury-automation-pipeline/
|
|- main.py                   # Entry point - run this
|- config.py                 # All settings and constants
|- data_generator.py         # Synthetic data generation
|- etl_pipeline.py           # Extract, Validate, Transform, Load
|- database.py               # SQLite repository and queries
|- analyzer.py               # Anomaly detection and commentary
|- visualizer.py             # Chart generation
|- report_generator.py       # Excel workbook builder
|- requirements.txt
|
|- sql/
|   |- schema.sql            # Table definitions and indexes
|   |- queries.sql           # Reference queries with window functions
|
|- data/
|   |- raw/                  # Auto-generated CSVs (Step 1)
|   |- processed/            # Rejected-row audit files (Step 2)
|
|- reports/                  # All outputs: PNGs, Excel, run log
|
|- tests/
    |- test_pipeline.py      # 17 unit tests across 4 test classes
```

---

## Setup and Run

**Install dependencies**
```
pip install -r requirements.txt
```

**Run the full pipeline**
```
python main.py
```

**Run unit tests**
```
python -m pytest tests/ -v
```

Each run takes roughly 2-3 seconds and writes all outputs to `reports/`.

---

## Outputs

| File | Description |
|---|---|
| `01_monthly_cash_trend.png` | Monthly balance trend per entity |
| `02_fx_exposure.png` | FX volume by currency and transaction type |
| `03_anomaly_scatter.png` | Daily movements with anomalies highlighted |
| `Treasury_Report_[timestamp].xlsx` | Formatted 5-sheet Excel workbook |
| `run_[timestamp].log` | Full pipeline execution log |

---

## How It Maps to the Role

| JD Requirement | Implementation |
|---|---|
| Automation for data extraction, transformation, validation | 4-stage ETL in `etl_pipeline.py` |
| Analyze large datasets, identify trends and anomalies | Z-score detection in `analyzer.py` |
| Data repository, maintained and updated | SQLite with schema and indexes in `database.py` |
| Monthly and quarterly summaries | Window-function SQL query and Excel output |
| Spreadsheets and variance commentary | `report_generator.py` with auto-commentary |
| SQL and Python | SQLite queries with CTEs and window functions |
| Data visualisation tools | 3 matplotlib charts, Power BI compatible |
| SDLC awareness | Modular design, config-driven, unit tested |
| Finance concepts in a multinational setting | 5-entity treasury simulation with FX and instruments |

---

All data is synthetically generated for demonstration purposes only.
No real American Express data is used.
