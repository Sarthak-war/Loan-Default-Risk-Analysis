"""Build the multi-sheet executive Excel workbook (excel/loan_analysis_report.xlsx).

Creates all 7 requested worksheets:
    1. Raw_Data
    2. Cleaned_Data
    3. Loan_KPIs
    4. Risk_Analysis
    5. Funnel_Analysis
    6. Monthly_Trends
    7. Executive_Dashboard

Uses live Excel formulas (SUMIFS, COUNTIFS, AVERAGEIFS, IFERROR, _xlfn.XLOOKUP),
structured Excel Tables (ready for Pivot Tables & Power Query), conditional
formatting, and embedded openpyxl charts.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "synthetic_loan_applications.csv"
CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_loan_data.csv"
EXCEL_PATH = PROJECT_ROOT / "excel" / "loan_analysis_report.xlsx"

# Banking color theme
NAVY_HEX = "1B365D"
SLATE_HEX = "2C5282"
LIGHT_BLUE_HEX = "EBF3FA"
ZEBRA_HEX = "F7FAFC"
BORDER_HEX = "CBD5E0"
WHITE_HEX = "FFFFFF"
KPI_BG_HEX = "EDF2F7"

FONT_TITLE = Font(name="Calibri", size=16, bold=True, color=NAVY_HEX)
FONT_SUBTITLE = Font(name="Calibri", size=10, italic=True, color="4A5568")
FONT_SECTION = Font(name="Calibri", size=12, bold=True, color=NAVY_HEX)
FONT_HEADER = Font(name="Calibri", size=10, bold=True, color=WHITE_HEX)
FONT_BODY = Font(name="Calibri", size=10, color="1A202C")
FONT_BOLD = Font(name="Calibri", size=10, bold=True, color="1A202C")
FONT_KPI_VAL = Font(name="Calibri", size=16, bold=True, color=NAVY_HEX)
FONT_KPI_LBL = Font(name="Calibri", size=9, bold=True, color="4A5568")

FILL_HEADER = PatternFill(start_color=NAVY_HEX, end_color=NAVY_HEX, fill_type="solid")
FILL_SUBHEADER = PatternFill(start_color=SLATE_HEX, end_color=SLATE_HEX, fill_type="solid")
FILL_ZEBRA = PatternFill(start_color=ZEBRA_HEX, end_color=ZEBRA_HEX, fill_type="solid")
FILL_KPI = PatternFill(start_color=KPI_BG_HEX, end_color=KPI_BG_HEX, fill_type="solid")
FILL_ACCENT = PatternFill(start_color=LIGHT_BLUE_HEX, end_color=LIGHT_BLUE_HEX, fill_type="solid")

THIN_SIDE = Side(style="thin", color=BORDER_HEX)
MED_NAVY = Side(style="medium", color=NAVY_HEX)
BORDER_CELL = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
BORDER_KPI = Border(left=MED_NAVY, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

CLEANED_EXPORT_COLS = [
    "loan_id",
    "member_id",
    "loan_amount",
    "funded_amount",
    "annual_income",
    "employment_length",
    "home_ownership",
    "loan_grade",
    "loan_purpose",
    "interest_rate",
    "term_months",
    "debt_to_income",
    "credit_score",
    "application_date",
    "approval_date",
    "disbursement_date",
    "first_payment_date",
    "last_payment_date",
    "loan_status",
    "total_payment",
    "outstanding_balance",
    "default_flag",
    "state",
    "verification_status",
    "installment_amount",
    "is_approved",
    "is_disbursed",
    "funnel_stage",
    "income_band",
    "credit_score_band",
    "loan_amount_band",
    "loan_duration_category",
    "loan_month",
    "disbursement_month",
    "borrower_risk_category",
]


def _style_header_row(ws, row_idx: int, max_col: int) -> None:
    for col_idx in range(1, max_col + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.font = FONT_HEADER
        cell.fill = FILL_HEADER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER_CELL
    ws.row_dimensions[row_idx].height = 24


def _write_dataframe_sheet(ws, df: pd.DataFrame, table_name: str) -> None:
    """Write a DataFrame to an openpyxl sheet as a styled Excel Table."""
    headers = list(df.columns)
    ws.append(headers)
    _style_header_row(ws, 1, len(headers))

    for row_vals in df.itertuples(index=False, name=None):
        clean_row = [None if pd.isna(v) else v for v in row_vals]
        ws.append(clean_row)

    max_row = len(df) + 1
    max_col = len(headers)
    end_col_letter = get_column_letter(max_col)
    tab = Table(displayName=table_name, ref=f"A1:{end_col_letter}{max_row}")
    tab.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(tab)
    ws.freeze_panes = "A2"

    # Format currency & percentage columns gently without looping every cell in 12k rows excessively
    for idx, col in enumerate(headers, start=1):
        col_letter = get_column_letter(idx)
        max_len = max(len(str(col)), 12)
        if col in {"loan_purpose", "income_band", "credit_score_band", "loan_duration_category", "funnel_stage"}:
            max_len = 24
        ws.column_dimensions[col_letter].width = max_len + 3


def _col_ref(col_name: str, n_rows: int) -> str:
    """Return absolute Excel range string for a column in Cleaned_Data."""
    idx = CLEANED_EXPORT_COLS.index(col_name) + 1
    letter = get_column_letter(idx)
    return f"Cleaned_Data!${letter}$2:${letter}${n_rows + 1}"


def build_workbook(
    raw_path: Path = RAW_PATH,
    cleaned_path: Path = CLEANED_PATH,
    output_path: Path = EXCEL_PATH,
) -> Path:
    """Create the complete 7-tab Excel analytics workbook."""
    raw_df = pd.read_csv(raw_path)
    clean_df = pd.read_csv(cleaned_path)
    clean_df = clean_df[CLEANED_EXPORT_COLS].copy()
    n_clean = len(clean_df)

    wb = Workbook()
    # Rename default sheet to Executive_Dashboard first, then reorder at end
    ws_dash = wb.active
    ws_dash.title = "Executive_Dashboard"
    ws_raw = wb.create_sheet("Raw_Data")
    ws_clean = wb.create_sheet("Cleaned_Data")
    ws_kpis = wb.create_sheet("Loan_KPIs")
    ws_risk = wb.create_sheet("Risk_Analysis")
    ws_funnel = wb.create_sheet("Funnel_Analysis")
    ws_monthly = wb.create_sheet("Monthly_Trends")

    # 1 & 2. Data Sheets
    _write_dataframe_sheet(ws_raw, raw_df, "tbl_RawData")
    _write_dataframe_sheet(ws_clean, clean_df, "tbl_CleanedData")

    # Column references in Cleaned_Data
    r_loan_id = _col_ref("loan_id", n_clean)
    r_loan_amt = _col_ref("loan_amount", n_clean)
    r_funded = _col_ref("funded_amount", n_clean)
    r_grade = _col_ref("loan_grade", n_clean)
    r_purpose = _col_ref("loan_purpose", n_clean)
    r_rate = _col_ref("interest_rate", n_clean)
    r_term = _col_ref("term_months", n_clean)
    r_status = _col_ref("loan_status", n_clean)
    r_payment = _col_ref("total_payment", n_clean)
    r_out_bal = _col_ref("outstanding_balance", n_clean)
    r_default = _col_ref("default_flag", n_clean)
    r_installment = _col_ref("installment_amount", n_clean)
    r_approved = _col_ref("is_approved", n_clean)
    r_disbursed = _col_ref("is_disbursed", n_clean)
    r_income_band = _col_ref("income_band", n_clean)
    r_credit_band = _col_ref("credit_score_band", n_clean)
    r_risk_cat = _col_ref("borrower_risk_category", n_clean)
    r_loan_month = _col_ref("loan_month", n_clean)
    r_disb_month = _col_ref("disbursement_month", n_clean)

    # =========================================================================
    # 3. Loan_KPIs Sheet (100% live formulas against Cleaned_Data)
    # =========================================================================
    ws_kpis["A1"] = "LOAN PORTFOLIO & FINANCIAL PERFORMANCE KPIs"
    ws_kpis["A1"].font = FONT_TITLE
    ws_kpis["A2"] = "Synthetic Consumer Loan Portfolio | All metrics dynamically calculated from Cleaned_Data"
    ws_kpis["A2"].font = FONT_SUBTITLE

    kpi_headers = ["KPI Code", "Metric Name", "Value", "Formula / Definition"]
    for c, h in enumerate(kpi_headers, 1):
        ws_kpis.cell(row=4, column=c, value=h)
    _style_header_row(ws_kpis, 4, 4)

    kpi_rows = [
        ("KPI-01", "Total Applications Received", f"=COUNT({r_loan_id})", "#,##0", "Total unique loan applications submitted"),
        ("KPI-02", "Approved Loans", f"=SUM({r_approved})", "#,##0", "Applications with non-null approval_date"),
        ("KPI-03", "Disbursed Loans", f"=SUM({r_disbursed})", "#,##0", "Approved loans with disbursement_date & funded_amount > 0"),
        ("KPI-04", "Approval Conversion Rate", "=IFERROR(C6/C5,0)", "0.00%", "Approved Loans / Total Applications"),
        ("KPI-05", "Approval-to-Disbursement Rate", "=IFERROR(C7/C6,0)", "0.00%", "Disbursed Loans / Approved Loans"),
        ("KPI-06", "Overall Funnel Conversion Rate", "=IFERROR(C7/C5,0)", "0.00%", "Disbursed Loans / Total Applications"),
        ("KPI-07", "Total Requested Amount ($)", f"=SUM({r_loan_amt})", "$#,##0.00", "Sum of requested loan_amount across all applications"),
        ("KPI-08", "Total Funded / Issued Volume ($)", f"=SUMIFS({r_funded},{r_disbursed},1)", "$#,##0.00", "Total funded_amount disbursed"),
        ("KPI-09", "Average Disbursed Loan Size ($)", f"=AVERAGEIFS({r_funded},{r_disbursed},1)", "$#,##0.00", "Mean funded_amount across disbursed loans"),
        ("KPI-10", "Total Collected Payments ($)", f"=SUMIFS({r_payment},{r_disbursed},1)", "$#,##0.00", "Cumulative principal + interest collected"),
        ("KPI-11", "Total Outstanding Balance ($)", f"=SUMIFS({r_out_bal},{r_disbursed},1)", "$#,##0.00", "Remaining principal balance on active & charged-off loans"),
        ("KPI-12", "Collection Efficiency (%)", "=IFERROR(C14/C12,0)", "0.00%", "Total Collected Payments / Total Funded Volume"),
        ("KPI-13", "Charged-Off Default Count", f"=SUMIFS({r_default},{r_disbursed},1)", "#,##0", "Count of loans with loan_status = Charged Off"),
        ("KPI-14", "Overall Default Rate (%)", "=IFERROR(C17/C7,0)", "0.00%", "Charged-Off Defaults / Disbursed Loans"),
        ("KPI-15", "Average Interest Rate (%)", f"=AVERAGEIFS({r_rate},{r_disbursed},1)/100", "0.00%", "Mean annual interest rate on disbursed loans"),
        ("KPI-16", "Average Monthly Installment ($)", f"=AVERAGEIFS({r_installment},{r_disbursed},1)", "$#,##0.00", "Mean scheduled monthly installment"),
    ]

    for i, (code, name, formula, num_fmt, desc) in enumerate(kpi_rows, start=5):
        ws_kpis.cell(row=i, column=1, value=code).font = FONT_BOLD
        ws_kpis.cell(row=i, column=2, value=name).font = FONT_BODY
        val_cell = ws_kpis.cell(row=i, column=3, value=formula)
        val_cell.font = FONT_BOLD
        val_cell.number_format = num_fmt
        val_cell.alignment = Alignment(horizontal="right")
        ws_kpis.cell(row=i, column=4, value=desc).font = FONT_BODY
        for c in range(1, 5):
            cell = ws_kpis.cell(row=i, column=c)
            cell.border = BORDER_CELL
            if i % 2 == 1:
                cell.fill = FILL_ZEBRA

    # Status Breakdown Table on Loan_KPIs
    ws_kpis["A23"] = "Disbursed Portfolio Breakdown by Loan Status"
    ws_kpis["A23"].font = FONT_SECTION
    status_headers = ["Loan Status", "Loan Count", "Share (%)", "Funded Amount ($)", "Collected ($)", "Outstanding ($)"]
    for c, h in enumerate(status_headers, 1):
        ws_kpis.cell(row=24, column=c, value=h)
    _style_header_row(ws_kpis, 24, 6)

    for idx, st in enumerate(["Fully Paid", "Current", "Late", "Charged Off"], start=25):
        ws_kpis.cell(row=idx, column=1, value=st).font = FONT_BOLD
        c_cnt = ws_kpis.cell(row=idx, column=2, value=f'=COUNTIFS({r_disbursed},1,{r_status},A{idx})')
        c_shr = ws_kpis.cell(row=idx, column=3, value=f"=IFERROR(B{idx}/$C$7,0)")
        c_fnd = ws_kpis.cell(row=idx, column=4, value=f'=SUMIFS({r_funded},{r_disbursed},1,{r_status},A{idx})')
        c_col = ws_kpis.cell(row=idx, column=5, value=f'=SUMIFS({r_payment},{r_disbursed},1,{r_status},A{idx})')
        c_out = ws_kpis.cell(row=idx, column=6, value=f'=SUMIFS({r_out_bal},{r_disbursed},1,{r_status},A{idx})')
        c_cnt.number_format = "#,##0"
        c_shr.number_format = "0.0%"
        c_fnd.number_format = "$#,##0"
        c_col.number_format = "$#,##0"
        c_out.number_format = "$#,##0"
        for c in range(1, 7):
            ws_kpis.cell(row=idx, column=c).border = BORDER_CELL

    for col_idx, w in enumerate([16, 34, 18, 54, 18, 18], start=1):
        ws_kpis.column_dimensions[get_column_letter(col_idx)].width = w

    # =========================================================================
    # 4. Risk_Analysis Sheet
    # =========================================================================
    ws_risk["A1"] = "CREDIT RISK & DEFAULT SEGMENTATION ANALYSIS"
    ws_risk["A1"].font = FONT_TITLE
    ws_risk["A2"] = "Default rates, exposure, and collection performance across Grades, Income Bands, Credit Tiers & Purposes"
    ws_risk["A2"].font = FONT_SUBTITLE

    def _add_risk_table(start_row: int, title: str, dim_label: str, categories: list[str], col_ref: str) -> int:
        ws_risk.cell(row=start_row, column=1, value=title).font = FONT_SECTION
        hdr_row = start_row + 1
        headers = [dim_label, "Disbursed Loans", "Defaults", "Default Rate (%)", "Funded ($)", "Outstanding ($)", "Avg Rate (%)", "Collection Eff (%)"]
        for c, h in enumerate(headers, 1):
            ws_risk.cell(row=hdr_row, column=c, value=h)
        _style_header_row(ws_risk, hdr_row, len(headers))

        for offset, cat in enumerate(categories):
            r = hdr_row + 1 + offset
            ws_risk.cell(row=r, column=1, value=cat).font = FONT_BOLD
            c2 = ws_risk.cell(row=r, column=2, value=f"=COUNTIFS({r_disbursed},1,{col_ref},A{r})")
            c3 = ws_risk.cell(row=r, column=3, value=f"=SUMIFS({r_default},{r_disbursed},1,{col_ref},A{r})")
            c4 = ws_risk.cell(row=r, column=4, value=f"=IFERROR(C{r}/B{r},0)")
            c5 = ws_risk.cell(row=r, column=5, value=f"=SUMIFS({r_funded},{r_disbursed},1,{col_ref},A{r})")
            c6 = ws_risk.cell(row=r, column=6, value=f"=SUMIFS({r_out_bal},{r_disbursed},1,{col_ref},A{r})")
            c7 = ws_risk.cell(row=r, column=7, value=f"=IFERROR(AVERAGEIFS({r_rate},{r_disbursed},1,{col_ref},A{r})/100,0)")
            c8 = ws_risk.cell(row=r, column=8, value=f"=IFERROR(SUMIFS({r_payment},{r_disbursed},1,{col_ref},A{r})/E{r},0)")

            c2.number_format = "#,##0"
            c3.number_format = "#,##0"
            c4.number_format = "0.00%"
            c5.number_format = "$#,##0"
            c6.number_format = "$#,##0"
            c7.number_format = "0.00%"
            c8.number_format = "0.00%"
            for c in range(1, 9):
                cell = ws_risk.cell(row=r, column=c)
                cell.border = BORDER_CELL
                if r % 2 == 0:
                    cell.fill = FILL_ZEBRA

        end_row = hdr_row + len(categories)
        ws_risk.conditional_formatting.add(
            f"D{hdr_row + 1}:D{end_row}",
            ColorScaleRule(
                start_type="min", start_color="63BE7B",
                mid_type="percentile", mid_value=50, mid_color="FFEB84",
                end_type="max", end_color="F8696B",
            ),
        )
        return end_row

    r_end_grade = _add_risk_table(4, "A. Risk Profile by Loan Grade", "Loan Grade", ["A", "B", "C", "D", "E", "F", "G"], r_grade)
    r_end_inc = _add_risk_table(
        r_end_grade + 3,
        "B. Risk Profile by Income Band",
        "Income Band",
        ["Low (<$40K)", "Lower-Middle ($40K-$65K)", "Upper-Middle ($65K-$100K)", "High ($100K+)"],
        r_income_band,
    )
    r_end_cs = _add_risk_table(
        r_end_inc + 3,
        "C. Risk Profile by Credit Score Band",
        "Credit Score Band",
        ["Poor (<620)", "Fair (620-669)", "Good (670-739)", "Very Good (740-799)", "Excellent (800+)"],
        r_credit_band,
    )
    r_end_purp = _add_risk_table(
        r_end_cs + 3,
        "D. Risk Profile by Loan Purpose",
        "Loan Purpose",
        ["Debt Consolidation", "Credit Card", "Home Improvement", "Medical", "Education", "Small Business"],
        r_purpose,
    )
    _add_risk_table(
        r_end_purp + 3,
        "E. Risk Profile by Borrower Risk Tier (Heuristic Segmentation)",
        "Borrower Risk Tier",
        ["Low Risk", "Medium Risk", "High Risk"],
        r_risk_cat,
    )

    # Chart on Risk_Analysis: Default Rate by Grade
    chart_grade = BarChart()
    chart_grade.type = "col"
    chart_grade.title = "Default Rate (%) by Loan Grade"
    chart_grade.y_axis.title = "Default Rate"
    chart_grade.y_axis.number_format = "0%"
    chart_grade.legend = None
    data_ref = Reference(ws_risk, min_col=4, min_row=5, max_row=r_end_grade)
    cats_ref = Reference(ws_risk, min_col=1, min_row=6, max_row=r_end_grade)
    chart_grade.add_data(data_ref, titles_from_data=True)
    chart_grade.set_categories(cats_ref)
    chart_grade.height = 10
    chart_grade.width = 16
    ws_risk.add_chart(chart_grade, "J5")

    for col_idx, w in enumerate([26, 16, 12, 15, 16, 16, 13, 16], start=1):
        ws_risk.column_dimensions[get_column_letter(col_idx)].width = w

    # =========================================================================
    # 5. Funnel_Analysis Sheet
    # =========================================================================
    ws_funnel["A1"] = "LOAN ORIGINATION FUNNEL & CONVERSION ANALYSIS"
    ws_funnel["A1"].font = FONT_TITLE
    ws_funnel["A2"] = "Application -> Approval -> Disbursement conversion tracking"
    ws_funnel["A2"].font = FONT_SUBTITLE

    funnel_headers = ["Funnel Stage", "Loan Count", "Volume ($)", "Stage Conversion (%)", "Cumulative Conversion (%)", "Drop-Off Count"]
    for c, h in enumerate(funnel_headers, 1):
        ws_funnel.cell(row=4, column=c, value=h)
    _style_header_row(ws_funnel, 4, 6)

    funnel_formulas = [
        ("1. Applications Received", "=Loan_KPIs!C5", "=Loan_KPIs!C11", "=1", "=1", "=0"),
        ("2. Approved Loans", "=Loan_KPIs!C6", f"=SUMIFS({r_loan_amt},{r_approved},1)", "=IFERROR(B6/B5,0)", "=IFERROR(B6/B5,0)", "=B5-B6"),
        ("3. Disbursed Loans", "=Loan_KPIs!C7", "=Loan_KPIs!C12", "=IFERROR(B7/B6,0)", "=IFERROR(B7/B5,0)", "=B6-B7"),
    ]
    for offset, (stg, f_cnt, f_vol, f_sc, f_cc, f_drop) in enumerate(funnel_formulas):
        r = 5 + offset
        ws_funnel.cell(row=r, column=1, value=stg).font = FONT_BOLD
        c2 = ws_funnel.cell(row=r, column=2, value=f_cnt)
        c3 = ws_funnel.cell(row=r, column=3, value=f_vol)
        c4 = ws_funnel.cell(row=r, column=4, value=f_sc)
        c5 = ws_funnel.cell(row=r, column=5, value=f_cc)
        c6 = ws_funnel.cell(row=r, column=6, value=f_drop)
        c2.number_format = "#,##0"
        c3.number_format = "$#,##0"
        c4.number_format = "0.00%"
        c5.number_format = "0.00%"
        c6.number_format = "#,##0"
        for c in range(1, 7):
            ws_funnel.cell(row=r, column=c).border = BORDER_CELL

    # Funnel by Term
    ws_funnel["A10"] = "Conversion & Default Comparison by Loan Term"
    ws_funnel["A10"].font = FONT_SECTION
    term_headers = ["Term (Months)", "Applications", "Approved", "Disbursed", "Overall Conv (%)", "Default Rate (%)"]
    for c, h in enumerate(term_headers, 1):
        ws_funnel.cell(row=11, column=c, value=h)
    _style_header_row(ws_funnel, 11, 6)
    for offset, tm in enumerate([36, 60]):
        r = 12 + offset
        ws_funnel.cell(row=r, column=1, value=tm).font = FONT_BOLD
        c2 = ws_funnel.cell(row=r, column=2, value=f"=COUNTIF({r_term},A{r})")
        c3 = ws_funnel.cell(row=r, column=3, value=f"=COUNTIFS({r_term},A{r},{r_approved},1)")
        c4 = ws_funnel.cell(row=r, column=4, value=f"=COUNTIFS({r_term},A{r},{r_disbursed},1)")
        c5 = ws_funnel.cell(row=r, column=5, value=f"=IFERROR(D{r}/B{r},0)")
        c6 = ws_funnel.cell(row=r, column=6, value=f"=IFERROR(SUMIFS({r_default},{r_term},A{r},{r_disbursed},1)/D{r},0)")
        c2.number_format = "#,##0"
        c3.number_format = "#,##0"
        c4.number_format = "#,##0"
        c5.number_format = "0.00%"
        c6.number_format = "0.00%"
        for c in range(1, 7):
            ws_funnel.cell(row=r, column=c).border = BORDER_CELL

    chart_funnel = BarChart()
    chart_funnel.type = "bar"
    chart_funnel.title = "Loan Application Funnel (Count)"
    chart_funnel.legend = None
    chart_funnel.add_data(Reference(ws_funnel, min_col=2, min_row=4, max_row=7), titles_from_data=True)
    chart_funnel.set_categories(Reference(ws_funnel, min_col=1, min_row=5, max_row=7))
    chart_funnel.height = 9
    chart_funnel.width = 16
    ws_funnel.add_chart(chart_funnel, "H4")

    for col_idx, w in enumerate([26, 15, 18, 20, 22, 16], start=1):
        ws_funnel.column_dimensions[get_column_letter(col_idx)].width = w

    # =========================================================================
    # 6. Monthly_Trends Sheet
    # =========================================================================
    ws_monthly["A1"] = "MONTHLY APPLICATION & DISBURSEMENT TRENDS"
    ws_monthly["A1"].font = FONT_TITLE
    ws_monthly["A2"] = "Time-series origination volume, funded dollars, MoM growth, and cohort default rates"
    ws_monthly["A2"].font = FONT_SUBTITLE

    months = sorted(clean_df["loan_month"].dropna().unique().tolist())
    # Include any spillover disbursement months (e.g. 2026-01)
    disb_months = sorted(clean_df["disbursement_month"].dropna().unique().tolist())
    all_months = sorted(set(months).union(disb_months))

    m_headers = ["Month", "Applications", "Approved", "Disbursed Loans", "Disbursed Volume ($)", "MoM Volume Growth (%)", "Collected ($)", "Default Rate (%)"]
    for c, h in enumerate(m_headers, 1):
        ws_monthly.cell(row=4, column=c, value=h)
    _style_header_row(ws_monthly, 4, len(m_headers))

    for offset, m_str in enumerate(all_months):
        r = 5 + offset
        ws_monthly.cell(row=r, column=1, value=m_str).font = FONT_BOLD
        c2 = ws_monthly.cell(row=r, column=2, value=f'=COUNTIF({r_loan_month},A{r})')
        c3 = ws_monthly.cell(row=r, column=3, value=f'=COUNTIFS({r_loan_month},A{r},{r_approved},1)')
        c4 = ws_monthly.cell(row=r, column=4, value=f'=COUNTIFS({r_disb_month},A{r},{r_disbursed},1)')
        c5 = ws_monthly.cell(row=r, column=5, value=f'=SUMIFS({r_funded},{r_disb_month},A{r},{r_disbursed},1)')
        c6 = ws_monthly.cell(row=r, column=6, value=0 if offset == 0 else f'=IFERROR((E{r}-E{r-1})/E{r-1},0)')
        c7 = ws_monthly.cell(row=r, column=7, value=f'=SUMIFS({r_payment},{r_disb_month},A{r},{r_disbursed},1)')
        c8 = ws_monthly.cell(row=r, column=8, value=f'=IFERROR(SUMIFS({r_default},{r_disb_month},A{r},{r_disbursed},1)/D{r},0)')

        c2.number_format = "#,##0"
        c3.number_format = "#,##0"
        c4.number_format = "#,##0"
        c5.number_format = "$#,##0"
        c6.number_format = "0.00%"
        c7.number_format = "$#,##0"
        c8.number_format = "0.00%"
        for c in range(1, 9):
            cell = ws_monthly.cell(row=r, column=c)
            cell.border = BORDER_CELL
            if r % 2 == 0:
                cell.fill = FILL_ZEBRA

    m_end_row = 4 + len(all_months)
    line_chart = LineChart()
    line_chart.title = "Monthly Disbursed Volume ($)"
    line_chart.y_axis.title = "USD"
    line_chart.add_data(Reference(ws_monthly, min_col=5, min_row=4, max_row=m_end_row), titles_from_data=True)
    line_chart.set_categories(Reference(ws_monthly, min_col=1, min_row=5, max_row=m_end_row))
    line_chart.height = 11
    line_chart.width = 18
    ws_monthly.add_chart(line_chart, "J5")

    for col_idx, w in enumerate([13, 14, 12, 16, 20, 20, 16, 16], start=1):
        ws_monthly.column_dimensions[get_column_letter(col_idx)].width = w

    # =========================================================================
    # 7. Executive_Dashboard Sheet (KPI Cards + XLOOKUP Loan/Grade Inspector + Charts)
    # =========================================================================
    ws_dash.views.sheetView[0].showGridLines = False
    ws_dash["B2"] = "LOAN DEFAULT RISK & FUNNEL ANALYTICS — EXECUTIVE DASHBOARD"
    ws_dash["B2"].font = FONT_TITLE
    ws_dash["B3"] = "Portfolio Summary (Synthetic Data modeled on LendingClub schema | Seed = 42)"
    ws_dash["B3"].font = FONT_SUBTITLE

    kpi_cards = [
        ("B", 5, "TOTAL APPLICATIONS", "=Loan_KPIs!C5", "#,##0"),
        ("D", 5, "APPROVED LOANS", "=Loan_KPIs!C6", "#,##0"),
        ("F", 5, "DISBURSED LOANS", "=Loan_KPIs!C7", "#,##0"),
        ("H", 5, "TOTAL FUNDED VOLUME", "=Loan_KPIs!C12", "$#,##0"),
        ("B", 8, "OVERALL CONVERSION", "=Loan_KPIs!C10", "0.0%"),
        ("D", 8, "PORTFOLIO DEFAULT RATE", "=Loan_KPIs!C18", "0.00%"),
        ("F", 8, "COLLECTION EFFICIENCY", "=Loan_KPIs!C16", "0.0%"),
        ("H", 8, "OUTSTANDING BALANCE", "=Loan_KPIs!C15", "$#,##0"),
    ]
    for col_l, row_n, lbl, formula, fmt in kpi_cards:
        col_i = ws_dash[f"{col_l}{row_n}"].column
        c_lbl = ws_dash.cell(row=row_n, column=col_i, value=lbl)
        c_val = ws_dash.cell(row=row_n + 1, column=col_i, value=formula)
        c_lbl.font = FONT_KPI_LBL
        c_val.font = FONT_KPI_VAL
        c_val.number_format = fmt
        for rr in (row_n, row_n + 1):
            ws_dash.cell(row=rr, column=col_i).fill = FILL_KPI
            ws_dash.cell(row=rr, column=col_i).border = BORDER_KPI

    # Interactive XLOOKUP Section (Modern Excel _xlfn.XLOOKUP)
    ws_dash["B12"] = "INTERACTIVE GRADE & LOAN LOOKUP (XLOOKUP)"
    ws_dash["B12"].font = FONT_SECTION

    ws_dash["B13"] = "Select Loan Grade (A-G):"
    ws_dash["B13"].font = FONT_BOLD
    ws_dash["C13"] = "D"
    ws_dash["C13"].font = FONT_BOLD
    ws_dash["C13"].fill = FILL_ACCENT
    ws_dash["C13"].border = BORDER_CELL

    ws_dash["B14"] = "Grade Disbursed Loans:"
    ws_dash["C14"] = "=_xlfn.XLOOKUP(C13,Risk_Analysis!$A$6:$A$12,Risk_Analysis!$B$6:$B$12,\"Not Found\")"
    ws_dash["C14"].number_format = "#,##0"

    ws_dash["B15"] = "Grade Default Rate:"
    ws_dash["C15"] = "=_xlfn.XLOOKUP(C13,Risk_Analysis!$A$6:$A$12,Risk_Analysis!$D$6:$D$12,0)"
    ws_dash["C15"].number_format = "0.00%"

    ws_dash["B16"] = "Grade Avg Interest Rate:"
    ws_dash["C16"] = "=_xlfn.XLOOKUP(C13,Risk_Analysis!$A$6:$A$12,Risk_Analysis!$G$6:$G$12,0)"
    ws_dash["C16"].number_format = "0.00%"

    ws_dash["B17"] = "Grade Outstanding Balance:"
    ws_dash["C17"] = "=_xlfn.XLOOKUP(C13,Risk_Analysis!$A$6:$A$12,Risk_Analysis!$F$6:$F$12,0)"
    ws_dash["C17"].number_format = "$#,##0"

    # Individual Loan ID XLOOKUP
    sample_loan_id = int(clean_df.loc[clean_df["is_disbursed"] == 1, "loan_id"].iloc[0])
    ws_dash["E13"] = "Lookup Loan ID:"
    ws_dash["E13"].font = FONT_BOLD
    ws_dash["F13"] = sample_loan_id
    ws_dash["F13"].font = FONT_BOLD
    ws_dash["F13"].fill = FILL_ACCENT
    ws_dash["F13"].border = BORDER_CELL

    ws_dash["E14"] = "Loan Grade:"
    ws_dash["F14"] = f"=_xlfn.XLOOKUP(F13,{r_loan_id},{r_grade},\"Not Found\")"
    ws_dash["E15"] = "Loan Status:"
    ws_dash["F15"] = f"=_xlfn.XLOOKUP(F13,{r_loan_id},{r_status},\"Not Disbursed\")"
    ws_dash["E16"] = "Funded Amount:"
    ws_dash["F16"] = f"=_xlfn.XLOOKUP(F13,{r_loan_id},{r_funded},0)"
    ws_dash["F16"].number_format = "$#,##0.00"
    ws_dash["E17"] = "Risk Tier:"
    ws_dash["F17"] = f"=_xlfn.XLOOKUP(F13,{r_loan_id},{r_risk_cat},\"N/A\")"

    for r in range(14, 18):
        for c in (2, 3, 5, 6):
            ws_dash.cell(row=r, column=c).border = BORDER_CELL

    # Dashboard Charts referencing Risk_Analysis and Monthly_Trends
    dash_chart1 = BarChart()
    dash_chart1.type = "col"
    dash_chart1.title = "Default Rate (%) by Loan Grade"
    dash_chart1.y_axis.number_format = "0%"
    dash_chart1.legend = None
    dash_chart1.add_data(Reference(ws_risk, min_col=4, min_row=5, max_row=r_end_grade), titles_from_data=True)
    dash_chart1.set_categories(Reference(ws_risk, min_col=1, min_row=6, max_row=r_end_grade))
    dash_chart1.height = 10
    dash_chart1.width = 16
    ws_dash.add_chart(dash_chart1, "B19")

    dash_chart2 = LineChart()
    dash_chart2.title = "Monthly Disbursed Volume ($)"
    dash_chart2.legend = None
    dash_chart2.add_data(Reference(ws_monthly, min_col=5, min_row=4, max_row=m_end_row), titles_from_data=True)
    dash_chart2.set_categories(Reference(ws_monthly, min_col=1, min_row=5, max_row=m_end_row))
    dash_chart2.height = 10
    dash_chart2.width = 16
    ws_dash.add_chart(dash_chart2, "F19")

    for col_idx, w in enumerate([4, 24, 18, 22, 22, 22, 18, 24, 18], start=1):
        ws_dash.column_dimensions[get_column_letter(col_idx)].width = w

    # Reorder sheets to exact specification:
    # 1. Raw_Data, 2. Cleaned_Data, 3. Loan_KPIs, 4. Risk_Analysis, 5. Funnel_Analysis, 6. Monthly_Trends, 7. Executive_Dashboard
    desired_order = [
        "Raw_Data",
        "Cleaned_Data",
        "Loan_KPIs",
        "Risk_Analysis",
        "Funnel_Analysis",
        "Monthly_Trends",
        "Executive_Dashboard",
    ]
    wb._sheets = [wb[name] for name in desired_order]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"[EXCEL REPORT SAVED] {output_path}")
    return output_path


if __name__ == "__main__":
    build_workbook()
