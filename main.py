import logging
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import REPORTS_DIR, DB_PATH

logging.basicConfig(
    level   = logging.INFO,
    format  = "%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt = "%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(
            os.path.join(REPORTS_DIR, f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
        ),
    ],
)
logger = logging.getLogger(__name__)

from data_generator   import TreasuryDataGenerator
from database         import TreasuryDB
from etl_pipeline     import ETLPipeline
from analyzer         import TreasuryAnalyzer
import visualizer     as viz
from report_generator import ExcelReportGenerator
import pandas as pd


def main():
    start = datetime.now()
    logger.info("=" * 55)
    logger.info("  TREASURY ANALYTICS AND REPORTING AUTOMATION")
    logger.info("  %s", start.strftime("%Y-%m-%d %H:%M:%S"))
    logger.info("=" * 55)

    logger.info("\n[STEP 1/5]  Generating synthetic data...")
    gen = TreasuryDataGenerator(seed=42)
    gen.save_raw_data()

    logger.info("\n[STEP 2/5]  Running ETL pipeline...")
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    with TreasuryDB() as db:
        db.create_schema()
        ETLPipeline(db).run()

    logger.info("\n[STEP 3/5]  Running analysis...")
    with TreasuryDB() as db:
        analyzer   = TreasuryAnalyzer(db)
        monthly_df = analyzer.monthly_summary()
        anomaly_df = analyzer.anomaly_report()
        comments   = analyzer.variance_commentary()
        fx_df      = db.fx_exposure_by_currency()
        logger.info("  Monthly rows:   %d", len(monthly_df))
        logger.info("  Anomalies:      %d", len(anomaly_df))
        logger.info("  Commentary:     %d entries", len(comments))

    logger.info("\n[STEP 4/5]  Generating charts...")
    with TreasuryDB() as db:
        full_cp = db.query("SELECT date, entity, daily_delta_usd FROM cash_positions ORDER BY entity, date")
    full_cp["date"] = pd.to_datetime(full_cp["date"])
    if not anomaly_df.empty:
        anomaly_df = anomaly_df.copy()
        anomaly_df["date"] = pd.to_datetime(anomaly_df["date"])

    viz.plot_monthly_trend(monthly_df)
    viz.plot_fx_exposure(fx_df)
    viz.plot_anomalies(anomaly_df, full_cp)

    logger.info("\n[STEP 5/5]  Building Excel report...")
    with TreasuryDB() as db:
        inst_df = db.query("SELECT * FROM treasury_instruments")

    rpt = ExcelReportGenerator()
    rpt.add_cover()
    rpt.add_monthly_cash_flow(monthly_df)
    rpt.add_fx_analysis(fx_df)
    rpt.add_anomaly_log(anomaly_df)
    rpt.add_variance_commentary(comments)
    rpt.save()

    elapsed = (datetime.now() - start).total_seconds()
    logger.info("\n" + "=" * 55)
    logger.info("  DONE  -  %.2f seconds", elapsed)
    logger.info("  Outputs written to: reports/")
    logger.info("=" * 55)


if __name__ == "__main__":
    main()
