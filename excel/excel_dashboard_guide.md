# Excel Reporting & Dashboard Guide (`loan_analysis_report.xlsx`)

This guide documents the structure, formulas, Pivot Table setup, `XLOOKUP` interactive inspector, and **Power Query** refresh workflow for [`excel/loan_analysis_report.xlsx`](loan_analysis_report.xlsx).

---

## 1. Workbook Architecture (7 Worksheets)

| # | Worksheet | Purpose | Key Excel Features Used |
| :--- | :--- | :--- | :--- |
| 1 | `Raw_Data` | Raw landing data (`tbl_RawData`, including duplicate & missing test records) | Structured Excel Table, Frozen Header |
| 2 | `Cleaned_Data` | Deduplicated, validated dataset with engineered bands (`tbl_CleanedData`) | Structured Excel Table (`35` columns), Frozen Header |
| 3 | `Loan_KPIs` | Executive KPI dictionary + Disbursed Loan Status breakdown | `COUNT`, `SUM`, `SUMIFS`, `COUNTIFS`, `AVERAGEIFS`, `IFERROR` |
| 4 | `Risk_Analysis` | Default rate, exposure, and collection efficiency by Grade, Income, Credit Score, Purpose, and Risk Tier | Dynamic `SUMIFS`/`COUNTIFS`, Color-Scale Conditional Formatting, Bar Chart |
| 5 | `Funnel_Analysis` | Application -> Approval -> Disbursement conversion & 36m vs 60m comparison | Cross-sheet KPI references, `IFERROR` conversion formulas, Funnel Bar Chart |
| 6 | `Monthly_Trends` | 24-month application & disbursement volume with MoM % growth | Dynamic time-series formulas, MoM growth calculation, Line Chart |
| 7 | `Executive_Dashboard` | Executive summary banner with 8 KPI cards, interactive `XLOOKUP` explorer, and charts | `_xlfn.XLOOKUP` (Excel 365/2021), KPI Cards, Linked Charts |

---

## 2. Interactive `XLOOKUP` Explorer (on `Executive_Dashboard`)

Cells `B13:F17` on `Executive_Dashboard` implement two live `XLOOKUP` panels:
1. **Grade Risk Lookup (`C13`)**: Enter any grade `A` through `G` in `C13` to dynamically pull Disbursed Loans, Default Rate, Average Interest Rate, and Outstanding Balance from `Risk_Analysis`.
2. **Individual Loan Lookup (`F13`)**: Enter any `loan_id` (e.g., `1000001`) in `F13` to retrieve Loan Grade, Loan Status, Funded Amount, and Borrower Risk Tier directly from `Cleaned_Data`.

---

## 3. Adding Native Pivot Tables (1-Click Setup in Microsoft Excel)

Because `openpyxl` does not synthesize binary PivotCache XML from scratch without Excel COM, `Cleaned_Data` is formatted as an official Excel Table (`tbl_CleanedData`) ready for instant Pivot Table creation:

1. Open `excel/loan_analysis_report.xlsx` in Microsoft Excel (Windows 10/11).
2. Click any cell inside `Cleaned_Data` (`tbl_CleanedData`).
3. Go to **Insert -> PivotTable -> From Table/Range** and place it on a new sheet (or alongside `Risk_Analysis`).
4. Recommended Pivot Views:
   - **Pivot 1 (Grade x Term Matrix):** Rows = `loan_grade`, Columns = `loan_duration_category`, Values = `Count of loan_id`, `Average of default_flag` (formatted as `%`), `Sum of funded_amount` (Filter: `is_disbursed = 1`).
   - **Pivot 2 (State Exposure):** Rows = `state`, Values = `Sum of funded_amount`, `Sum of outstanding_balance`, `Average of default_flag`, sorted descending by `Sum of funded_amount`.
5. Add **Slicers** (**PivotTable Analyze -> Insert Slicer**) for `loan_grade`, `income_band`, `loan_purpose`, and `term_months`.

---

## 4. Power Query M-Script for Automated CSV Refresh

To automatically refresh `Cleaned_Data` whenever `data/processed/cleaned_loan_data.csv` is updated by Python:

1. In Excel, go to **Data -> Get Data -> From Other Sources -> Blank Query**.
2. Open **Home -> Advanced Editor** and paste the following M-code (update the file path if your repository is stored elsewhere):

```powerquery
let
    Source = Csv.Document(
        File.Contents("C:\Users\keshe\.gemini\antigravity\scratch\Loan-Default-Risk-Analysis\data\processed\cleaned_loan_data.csv"),
        [Delimiter=",", Columns=35, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"loan_id", Int64.Type},
        {"member_id", Int64.Type},
        {"loan_amount", Currency.Type},
        {"funded_amount", Currency.Type},
        {"annual_income", Currency.Type},
        {"employment_length", Int64.Type},
        {"interest_rate", type number},
        {"term_months", Int64.Type},
        {"debt_to_income", type number},
        {"credit_score", Int64.Type},
        {"application_date", type date},
        {"approval_date", type date},
        {"disbursement_date", type date},
        {"first_payment_date", type date},
        {"last_payment_date", type date},
        {"total_payment", Currency.Type},
        {"outstanding_balance", Currency.Type},
        {"default_flag", Int64.Type},
        {"installment_amount", Currency.Type},
        {"is_approved", Int64.Type},
        {"is_disbursed", Int64.Type}
    })
in
    TypedTable
```

3. Click **Close & Load To... -> Existing Worksheet** (or Connection Only) to sync the refreshed dataset directly into your workbook.
