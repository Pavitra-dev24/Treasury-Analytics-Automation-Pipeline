import os
import logging
from datetime import datetime

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import REPORTS_DIR, REPORT_TITLE

logger = logging.getLogger(__name__)

C_NAVY   = "FF00175A"
C_BLUE   = "FF006FCF"
C_LIGHT  = "FFD4E7FA"
C_WHITE  = "FFFFFFFF"
C_ORANGE = "FFFF6600"
C_GREEN  = "FF1A7C3E"
C_RED    = "FFC0392B"
C_GREY   = "FFF5F7FA"


def _header(cell, bg=C_NAVY):
    cell.font      = Font(bold=True, color=C_WHITE, size=10)
    cell.fill      = PatternFill("solid", fgColor=bg)
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _border():
    s = Side(style="thin", color="FFCCCCCC")
    return Border(left=s, right=s, top=s, bottom=s)


def _auto_width(ws, extra=4):
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=8)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + extra, 50)


class ExcelReportGenerator:

    def __init__(self):
        self.wb = Workbook()
        self.wb.remove(self.wb.active)

    def add_cover(self):
        ws = self.wb.create_sheet("Cover")
        ws.sheet_view.showGridLines = False

        for row in ws.iter_rows(min_row=1, max_row=20, min_col=1, max_col=8):
            for cell in row:
                cell.fill = PatternFill("solid", fgColor="FFF0F4FA")

        ws.merge_cells("B3:H3")
        ws["B3"].value     = REPORT_TITLE
        ws["B3"].font      = Font(bold=True, size=18, color=C_NAVY)
        ws["B3"].alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[3].height = 32

        ws.merge_cells("B4:H4")
        ws["B4"].value = "American Express - Simulated Data"
        ws["B4"].font  = Font(size=12, color=C_BLUE)

        for col in range(2, 9):
            ws.cell(row=5, column=col).fill = PatternFill("solid", fgColor=C_BLUE)

        meta = [
            ("Generated On",     datetime.now().strftime("%d %B %Y  %H:%M")),
            ("Data Period",       "January 2024 - December 2024 (Simulated)"),
            ("Classification",    "INTERNAL - FOR DEMONSTRATION ONLY"),
        ]
        for i, (label, value) in enumerate(meta):
            r = 7 + i * 2
            ws.cell(row=r, column=2).value = label
            ws.cell(row=r, column=2).font  = Font(bold=True, color=C_NAVY, size=10)
            ws.cell(row=r, column=3).value = value
            ws.cell(row=r, column=3).font  = Font(size=10, color="FF333333")

        ws.column_dimensions["B"].width = 20
        ws.column_dimensions["C"].width = 45

    def add_monthly_cash_flow(self, monthly_df):
        ws   = self.wb.create_sheet("Monthly Cash Flow")
        cols = ["entity", "year_month", "avg_balance_usd", "max_balance_usd", "min_balance_usd", "mom_variance_pct"]
        df   = monthly_df[[c for c in cols if c in monthly_df.columns]].copy()
        df.columns = ["Entity", "Year-Month", "Avg Balance (USD M)", "Max Balance (USD M)", "Min Balance (USD M)", "MoM Variance %"]

        for i, col in enumerate(df.columns, 1):
            _header(ws.cell(row=1, column=i, value=col))

        for r, row in enumerate(dataframe_to_rows(df, index=False, header=False), start=2):
            for c, val in enumerate(row, start=1):
                cell        = ws.cell(row=r, column=c, value=val)
                cell.border = _border()
                if r % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor=C_GREY)
            var = ws.cell(row=r, column=6)
            if isinstance(row[5], (int, float)):
                if row[5] > 10:
                    var.font = Font(color=C_GREEN, bold=True)
                elif row[5] < -10:
                    var.font = Font(color=C_RED, bold=True)

        _auto_width(ws)

    def add_fx_analysis(self, fx_df):
        ws = self.wb.create_sheet("FX Analysis")
        for i, col in enumerate(fx_df.columns, 1):
            _header(ws.cell(row=1, column=i, value=str(col)), bg=C_BLUE)
        for r, row in enumerate(dataframe_to_rows(fx_df, index=False, header=False), start=2):
            for c, val in enumerate(row, start=1):
                cell        = ws.cell(row=r, column=c, value=val)
                cell.border = _border()
                if r % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor=C_GREY)
        _auto_width(ws)

    def add_anomaly_log(self, anomaly_df):
        ws = self.wb.create_sheet("Anomaly Log")
        cols = ["date", "entity", "amount_usd", "daily_delta_usd", "z_score"]
        df   = anomaly_df[[c for c in cols if c in anomaly_df.columns]].copy()
        hdrs = ["Date", "Entity", "Balance (USD M)", "Daily Delta (USD M)", "Z-Score"]

        for i, h in enumerate(hdrs, 1):
            _header(ws.cell(row=1, column=i, value=h), bg=C_ORANGE)
        for r, row in enumerate(dataframe_to_rows(df, index=False, header=False), start=2):
            for c, val in enumerate(row, start=1):
                cell        = ws.cell(row=r, column=c, value=val)
                cell.border = _border()
                cell.fill   = PatternFill("solid", fgColor="FFFFF3E0")
        _auto_width(ws)

    def add_variance_commentary(self, comments):
        ws   = self.wb.create_sheet("Variance Commentary")
        hdrs = ["Entity", "Period", "MoM Variance %", "Direction", "Commentary"]

        for i, h in enumerate(hdrs, 1):
            _header(ws.cell(row=1, column=i, value=h))

        for r, c in enumerate(comments, start=2):
            vals = [c["entity"], c["year_month"], c["mom_variance_pct"], c["direction"], c["commentary"]]
            for col, val in enumerate(vals, 1):
                cell           = ws.cell(row=r, column=col, value=val)
                cell.border    = _border()
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                if r % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor=C_GREY)
            ws.row_dimensions[r].height = 55

        ws.column_dimensions["E"].width = 70
        _auto_width(ws)
        ws.column_dimensions["E"].width = 70

    def save(self):
        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(REPORTS_DIR, f"Treasury_Report_{ts}.xlsx")
        self.wb.save(path)
        logger.info("Excel report saved: %s", path)
        return path
