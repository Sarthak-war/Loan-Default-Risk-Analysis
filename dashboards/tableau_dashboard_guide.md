# Tableau Public Dashboard Guide: LOAN DEFAULT RISK & FUNNEL ANALYTICS

> **Environment Note:** Tableau Desktop / Tableau Public is not installed in this local automation environment. Accordingly, no `.twb` or `.twbx` workbook file has been fabricated. Instead, this guide provides the exact Tableau-ready dataset ([`data/processed/tableau_loan_data.csv`](../data/processed/tableau_loan_data.csv)), calculated field formulas, dimensions/measures mapping, chart configurations, and step-by-step instructions to assemble the dashboard in Tableau Public (free on Windows 10/11).

---

## 1. Data Connection Setup

1. Open **Tableau Public** (Desktop Edition).
2. Under **Connect -> To a File -> Text file**, select:
   `data/processed/tableau_loan_data.csv`
3. Verify data types in the **Data Source** pane:
   - `loan_id`, `member_id` -> **String** (or Dimension)
   - `application_date`, `approval_date`, `disbursement_date`, `first_payment_date`, `last_payment_date` -> **Date**
   - `loan_month`, `disbursement_month` -> **String** (or parse via `DATEPARSE("yyyy-MM", [loan_month])`)
   - `state` -> Geographic Role: **State/Province** (United States)
   - `loan_amount`, `funded_amount`, `annual_income`, `interest_rate`, `debt_to_income`, `total_payment`, `outstanding_balance`, `installment_amount` -> **Number (decimal)**
   - `is_approved`, `is_disbursed`, `default_flag`, `term_months`, `credit_score` -> **Number (whole)**

---

## 2. Exact Tableau Calculated Fields

Create each calculated field via **Analysis -> Create Calculated Field**:

| Field Name | Exact Tableau Formula | Format |
| :--- | :--- | :--- |
| `Total Applications` | `COUNTD([loan_id])` | `#,##0` |
| `Approved Loans` | `SUM([is_approved])` | `#,##0` |
| `Disbursed Loans` | `SUM([is_disbursed])` | `#,##0` |
| `Approval Conversion Rate` | `SUM([is_approved]) / NULLIF(COUNTD([loan_id]), 0)` *(or `IF COUNTD([loan_id]) > 0 THEN SUM([is_approved]) / COUNTD([loan_id]) END`)* | `0.0%` |
| `Approval to Disbursal Rate` | `IF SUM([is_approved]) > 0 THEN SUM([is_disbursed]) / SUM([is_approved]) END` | `0.0%` |
| `Overall Funnel Conversion` | `IF COUNTD([loan_id]) > 0 THEN SUM([is_disbursed]) / COUNTD([loan_id]) END` | `0.0%` |
| `Total Disbursement Amount` | `SUM(IF [is_disbursed] = 1 THEN [funded_amount] ELSE 0 END)` | `$#,##0` |
| `Total Collected Amount` | `SUM(IF [is_disbursed] = 1 THEN [total_payment] ELSE 0 END)` | `$#,##0` |
| `Total Outstanding Amount` | `SUM(IF [is_disbursed] = 1 THEN [outstanding_balance] ELSE 0 END)` | `$#,##0` |
| `Default Count` | `SUM(IF [is_disbursed] = 1 THEN [default_flag] ELSE 0 END)` | `#,##0` |
| `Default Rate` | `IF SUM([is_disbursed]) > 0 THEN SUM(IF [is_disbursed] = 1 THEN [default_flag] ELSE 0 END) / SUM([is_disbursed]) END` | `0.00%` |
| `Collection Efficiency` | `IF [Total Disbursement Amount] > 0 THEN [Total Collected Amount] / [Total Disbursement Amount] END` | `0.0%` |
| `Avg Interest Rate` | `AVG(IF [is_disbursed] = 1 THEN [interest_rate] END) / 100` | `0.00%` |
| `Active Repayment Months` | `DATEDIFF('month', [disbursement_date], [last_payment_date])` | `#,##0` |
| `Cohort Tenure Bucket` | `IF [Active Repayment Months] <= 3 THEN "00-03M" ELSEIF [Active Repayment Months] <= 6 THEN "04-06M" ELSEIF [Active Repayment Months] <= 12 THEN "07-12M" ELSEIF [Active Repayment Months] <= 18 THEN "13-18M" ELSE "19M+" END` | String |

---

## 3. KPI Cards (Top Banner)

Create 6 minimal KPI sheets (put the measure on **Text**, center-align, bold `20pt` Navy `#1B365D`, label below in `9pt` Slate `#4A5568`):

1. **Total Applications** -> `[Total Applications]`
2. **Approved Loans** -> `[Approved Loans]`
3. **Disbursed Loans** -> `[Disbursed Loans]` (with subtitle `[Approval to Disbursal Rate]` conversion)
4. **Total Disbursement Amount** -> `[Total Disbursement Amount]`
5. **Default Rate** -> `[Default Rate]`
6. **Collection Efficiency** -> `[Collection Efficiency]`

---

## 4. Worksheet Chart Specifications (8 Charts)

1. **Loan Application Funnel**
   - *Type:* Horizontal Bar Chart (or Funnel using Measure Names/Values)
   - *Setup:* Place `Measure Names` on **Rows** (filtered to `Total Applications`, `Approved Loans`, `Disbursed Loans`) and `Measure Values` on **Columns** and **Size**. Color by `Measure Names` (`#1B365D`, `#336699`, `#2A9D8F`). Add count + `% of Total Applications` labels.
2. **Monthly Loan Disbursement Trend**
   - *Type:* Dual-Axis Combo Chart (Bars + Line)
   - *Columns:* `disbursement_month` (filter out `Null`)
   - *Rows:* `[Total Disbursement Amount]` (Bar, `#336699`) and `[Disbursed Loans]` (Line, `#E76F51`, synchronized or secondary axis).
3. **Default Rate by Loan Grade**
   - *Type:* Vertical Bar Chart
   - *Columns:* `loan_grade` (sorted A -> G)
   - *Rows:* `[Default Rate]`
   - *Color:* `[Default Rate]` (Sequential Red-Orange `#E9C46A` -> `#B22222`).
4. **Default Rate by Income Band**
   - *Type:* Vertical Bar Chart
   - *Columns:* `income_band` (manual sort: `Low (<$40K)`, `Lower-Middle ($40K-$65K)`, `Upper-Middle ($65K-$100K)`, `High ($100K+)`)
   - *Rows:* `[Default Rate]`
   - *Filter:* `is_disbursed = 1`
5. **Loan Purpose Distribution**
   - *Type:* Sorted Horizontal Bar Chart
   - *Rows:* `loan_purpose` (sorted descending by `[Total Disbursement Amount]`)
   - *Columns:* `[Total Disbursement Amount]`
   - *Color:* `[Default Rate]` (highlights high-risk purposes such as Small Business).
6. **Outstanding Loan Amount by Grade**
   - *Type:* Stacked Bar Chart
   - *Columns:* `loan_grade`
   - *Rows:* `[Total Outstanding Amount]`
   - *Color:* `loan_status_tableau` (`Current` = `#336699`, `Late` = `#E9C46A`, `Charged Off` = `#B22222`, `Fully Paid` = `#2A9D8F`).
7. **Geographic Loan Distribution**
   - *Type:* Filled Choropleth US Map
   - *Detail:* `state` (Country fixed to United States)
   - *Color:* `[Total Disbursement Amount]`
   - *Tooltip:* `[Disbursed Loans]`, `[Default Rate]`, `[Total Outstanding Amount]`.
8. **Cohort Repayment Heatmap**
   - *Type:* Highlight Table (Matrix)
   - *Rows:* `disbursement_month` (filter out `Null`)
   - *Columns:* `[Cohort Tenure Bucket]`
   - *Text & Color:* `[Collection Efficiency]` (Green-Blue sequential palette, formatted `0.0%`).
   - *Filter:* `is_disbursed = 1`.

---

## 5. Interactive Dashboard Layout & Global Filters

- **Dashboard Size:** Fixed Desktop `1440 x 960` px.
- **Title Banner:** `LOAN DEFAULT RISK & FUNNEL ANALYTICS` (Navy `#1B365D` background, white text, subtitle noting synthetic portfolio dataset).
- **Global Filters (Right or Top Filter Bar — Apply to All Using This Data Source):**
  1. `loan_grade` (Multiple Values Dropdown)
  2. `loan_purpose` (Multiple Values Dropdown)
  3. `income_band` (Multiple Values Dropdown)
  4. `term_months` (Single/Multiple Value List: 36, 60)
  5. `loan_status_tableau` (Multiple Values Dropdown)
  6. `state` (Multiple Values Dropdown)
  7. `loan_month` (Application Month Slider / Dropdown)
- **Visual Design Guidelines:**
  - Palette: Deep Navy (`#1B365D`), Slate Blue (`#336699`), Teal (`#2A9D8F`) for positive/repaid metrics, Coral/Crimson (`#E76F51` / `#B22222`) strictly for defaults/risk alerts.
  - Enable **Use as Filter** on the US Map and Loan Grade bar chart for cross-filtering.
  - Save screenshots of the completed dashboard into `dashboards/dashboard_screenshots/`.
