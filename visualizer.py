import os
import logging

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import numpy as np

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import REPORTS_DIR

logger = logging.getLogger(__name__)

PALETTE    = ["#006FCF", "#00175A", "#FF6600", "#1A7C3E", "#9B59B6"]
BG_COLOR   = "#FAFBFC"
GRID_COLOR = "#E8EDF2"

plt.rcParams.update({
    "font.family":       "DejaVu Sans",
    "axes.spines.top":   False,
    "axes.spines.right": False,
    "axes.facecolor":    BG_COLOR,
    "figure.facecolor":  "white",
    "grid.color":        GRID_COLOR,
    "grid.linestyle":    "--",
    "grid.alpha":        0.7,
})


def _save(fig, filename):
    path = os.path.join(REPORTS_DIR, filename)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    logger.info("Chart saved: %s", filename)
    return path


def plot_monthly_trend(monthly_df):
    fig, ax = plt.subplots(figsize=(12, 5))
    for i, (entity, grp) in enumerate(monthly_df.groupby("entity")):
        grp = grp.sort_values("year_month")
        ax.plot(grp["year_month"], grp["avg_balance_usd"],
                marker="o", markersize=4, linewidth=2,
                color=PALETTE[i % len(PALETTE)], label=entity)
    ax.set_title("Monthly Average Cash Balance by Entity (USD M)",
                 fontsize=13, fontweight="bold", color="#00175A")
    ax.set_xlabel("Month", fontsize=10)
    ax.set_ylabel("Avg Balance (USD M)", fontsize=10)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}M"))
    plt.xticks(rotation=45, ha="right", fontsize=8)
    ax.legend(fontsize=9)
    ax.grid(True, axis="y")
    fig.tight_layout()
    return _save(fig, "01_monthly_cash_trend.png")


def plot_fx_exposure(fx_df):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    ccy_totals = fx_df.groupby("buy_currency")["total_volume_usd_m"].sum()
    ax1.pie(ccy_totals.values, labels=ccy_totals.index,
            colors=PALETTE[:len(ccy_totals)], autopct="%1.1f%%",
            startangle=140, wedgeprops={"edgecolor": "white", "linewidth": 1.2})
    ax1.set_title("FX Volume by Buy Currency", fontsize=12, fontweight="bold", color="#00175A")

    type_totals = fx_df.groupby("transaction_type")["total_volume_usd_m"].sum()
    ax2.bar(type_totals.index, type_totals.values,
            color=PALETTE[:len(type_totals)], edgecolor="white")
    ax2.set_title("FX Volume by Transaction Type", fontsize=12, fontweight="bold", color="#00175A")
    ax2.set_ylabel("Total Volume (USD M)", fontsize=10)
    ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}M"))
    ax2.grid(True, axis="y")

    fig.suptitle("FX Transaction Exposure Analysis", fontsize=13, fontweight="bold", color="#00175A")
    fig.tight_layout()
    return _save(fig, "02_fx_exposure.png")


def plot_anomalies(anomaly_df, full_df):
    entities = sorted(full_df["entity"].unique())
    fig, axes = plt.subplots(len(entities), 1, figsize=(13, 3 * len(entities)), sharex=True)
    if len(entities) == 1:
        axes = [axes]

    for ax, entity in zip(axes, entities):
        grp  = full_df[full_df["entity"] == entity].sort_values("date")
        anom = anomaly_df[anomaly_df["entity"] == entity]
        ax.scatter(grp["date"], grp["daily_delta_usd"],
                   s=8, color=PALETTE[0], alpha=0.4, label="Normal")
        if not anom.empty:
            ax.scatter(anom["date"], anom["daily_delta_usd"],
                       s=60, color="#FF6600", zorder=5, marker="x", label="Anomaly")
        ax.axhline(0, color="#AAAAAA", linewidth=0.8, linestyle="--")
        ax.set_title(entity, fontsize=10, fontweight="bold", color="#00175A")
        ax.set_ylabel("Daily Delta (USD M)", fontsize=8)
        ax.grid(True, axis="y")
        ax.legend(fontsize=7, loc="upper right")

    fig.suptitle("Daily Cash Movement - Anomaly Detection (Z-Score)", fontsize=13, fontweight="bold", color="#00175A")
    plt.xticks(rotation=45, ha="right", fontsize=7)
    fig.tight_layout()
    return _save(fig, "03_anomaly_scatter.png")
