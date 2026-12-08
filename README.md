<div align="center">

# Loan Default Risk & Funnel Analytics

**End-to-End Credit Risk, Origination Funnel, Cohort Seasoning & BI Portfolio Project**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Pipeline-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Excel](https://img.shields.io/badge/Excel-XLOOKUP%20%26%20Power%20Query-217346?style=for-the-badge&logo=microsoft-excel&logoColor=white)
![Tableau](https://img.shields.io/badge/Tableau-Public%20Blueprint-E97627?style=for-the-badge&logo=tableau&logoColor=white)
![Tests](https://img.shields.io/badge/Pytest-7%2F7%20Passing-2A9D8F?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-1B365D?style=for-the-badge)

</div>

---

> [!NOTE]
> **Synthetic Data Disclosure:** This pipeline first checks `data/raw/` for the public [LendingClub dataset](https://www.kaggle.com/datasets/wordsforthewise/lending-club). Because no raw Kaggle CSV was present locally, all metrics and charts below are computed on a reproducible **synthetic** dataset (`data/raw/synthetic_loan_applications.csv`, `seed = 42`, snapshot date `2026-11-30`) modeled on LendingClub's schema and realistic consumer credit relationships. Synthetic results are never presented as actual historical LendingClub findings.

---

## Executive KPI Scorecard (Synthetic Portfolio)

| Origination & Volume KPI | Value | Risk & Repayment KPI | Value |
| :--- | :---: | :--- | :---: |
| **Applications Received** | **12,500** (`$253.56M`) | **Total Funded / Issued** | **$233,390,750** |
| **Approved Loans** | **11,782** (`94.26%`) | **Total Collected Payments** | **$176,458,181** |
| **Disbursed Loans** | **11,387** (`96.65%` of approved) | **Collection Efficiency** | **75.61%** |
| **End-to-End Conversion** | **91.10%** | **Total Outstanding Balance** | **$96,568,584** |
| **Avg Disbursed Loan** | **$20,496.25** | **Overall Default Rate** | **16.25%** (`1,850` Charged Off) |
| **Avg Interest Rate** | **14.86%** | **Avg Monthly Installment** | **$637.85** |

---

## Where to View the Dashboards & Visuals

| Deliverable | Location | Status | How to View |
| :--- | :--- | :---: | :--- |
| **Excel Executive Dashboard** | [`excel/loan_analysis_report.xlsx`](excel/loan_analysis_report.xlsx) | Ready | Open in Microsoft Excel -> **`Executive_Dashboard`** tab (KPI cards, `_xlfn.XLOOKUP` Grade & Loan lookup, charts) + 6 supporting tabs (`Raw_Data`, `Cleaned_Data`, `Loan_KPIs`, `Risk_Analysis`, `Funnel_Analysis`, `Monthly_Trends`). |
| **12 Visual Charts (PNG)** | [`reports/figures/`](reports/figures/) | Ready | Browse directly on GitHub or locally (`01_` through `12_`). |
| **Executed Notebooks** | [`notebooks/`](notebooks/) | Ready | Click any `.ipynb` file (`01_`–`04_`) on GitHub to view embedded tables & Matplotlib/Seaborn plots. |
| **Tableau Public Dashboard** | [`dashboards/tableau_dashboard_guide.md`](dashboards/tableau_dashboard_guide.md) | Build Guide | Connect free **Tableau Public** to [`data/processed/tableau_loan_data.csv`](data/processed/tableau_loan_data.csv) and follow the exact calculated fields, 8 chart specs, and 7 global filters. *(No `.twbx` is bundled because Tableau Desktop/Public is not installed in the build environment.)* |

---

## Visual Highlights

### 1. Origination Funnel & Monthly Disbursement Trend
| Loan Application Funnel | Monthly Disbursement Volume ($M) |
| :---: | :---: |
| ![Loan Application Funnel](reports/figures/12_loan_application_funnel.png) | ![Monthly Disbursement Trends](reports/figures/07_loan_disbursement_trends.png) |

### 2. Credit Risk Drivers (Loan Grade, Income Band & Credit Score)
| Default Rate by Loan Grade | Default Rate by Income Band |
| :---: | :---: |
| ![Default Rate by Grade](reports/figures/03_default_rate_by_grade.png) | ![Default Rate by Income Band](reports/figures/04_default_rate_by_income_band.png) |

| Default Rate by Credit Score | Cohort Cumulative Collection Matrix |
| :---: | :---: |
| ![Default Rate by Credit Score](reports/figures/06_default_rate_by_credit_score.png) | ![Cohort Repayment Heatmap](reports/figures/11_cohort_repayment_heatmap.png) |

---

## Key Analytical Insights

1. **Severe Risk Concentration in Sub-Prime Grades (E–G):** Default rates climb monotonically from **1.30%** (Grade A) and **3.10%** (Grade B) to **33.40%** (Grade E), **50.62%** (Grade F), and **64.09%** (Grade G). Grades E–G represent **22.5%** of disbursed loans yet generate **66.0%** (`1,221 / 1,850`) of all defaults.
2. **Income & Credit Score Gradients:** Low-income borrowers (`<$40K`) default at **30.89%** versus **5.02%** for High-income (`$100K+`) borrowers. Credit score bands show a steep drop from **60.00%** (`Poor <620`) and **32.50%** (`Fair 620–669`) down to **8.20%** (`Good 670–739`) and **0.41%** (`Excellent 800+`).
3. **Tenure & Purpose Risk:** **60-month** loans exhibit higher default risk (**17.21%** vs. **15.90%**) and lower cumulative collection efficiency (**64.02%** vs. **80.36%**) than **36-month** loans. **Small Business** (**20.83%**) and **Medical** (**18.96%**) purposes carry the highest default rates.
4. **Geographic Concentration:** Top 5 states by funded exposure — **CA** (`$28.76M`), **TX** (`$22.04M`), **NY** (`$19.40M`), **FL** (`$17.84M`), and **IL** (`$10.63M`) — represent **42.3%** of total issued volume.
5. **Borrower Risk Segmentation (Heuristic):** Using transparent application-time rules (credit score, DTI, grade, term — *not* a production credit-scoring model), **High Risk** borrowers (`27.98%` of loans) experience a **42.28%** default rate versus **12.77%** (`Medium Risk`) and **1.67%** (`Low Risk`), isolating **72.8%** of total defaults.
6. **Cohort Seasoning Bias Control:** Early Q1–Q2 2024 cohorts (29–34 months seasoned) reach **91.0%–100.5%** collection efficiency, whereas late-2025/2026 cohorts show lower collection and default ratios because they have not yet matured (right-censoring).

> Full answers to all **13 business questions** and underwriting recommendations are available in [`reports/business_insights.md`](reports/business_insights.md) and [`reports/executive_summary.md`](reports/executive_summary.md).

---

## Repository Architecture

```text
Loan-Default-Risk-Analysis/
├── data/
│   ├── raw/                        # Raw CSV (synthetic_loan_applications.csv)
│   └── processed/                  # Cleaned CSV, Tableau CSV, cohort & KPI summaries
├── sql/                            # MySQL 8.0 scripts (DB, DDL, ETL, KPIs, Risk, Funnel, Cohorts)
├── notebooks/                      # 4 executed Jupyter notebooks with charts & outputs
├── src/                            # Python generation, cleaning, validation, analysis & Excel builder
├── dashboards/
│   ├── tableau_dashboard_guide.md  # Calculated fields, 8 charts, 7 filters & layout guide
│   └── dashboard_screenshots/      # Target folder for exported Tableau screenshots
├── excel/
│   ├── loan_analysis_report.xlsx   # 7-sheet workbook (XLOOKUP, dynamic formulas, charts)
│   └── excel_dashboard_guide.md    # Pivot Table slicers & Power Query M-script guide
├── reports/
│   ├── figures/                    # 12 publication-ready PNG visualizations
│   ├── business_insights.md        # 13 business questions answered + risk actions
│   └── executive_summary.md        # Leadership one-pager
├── tests/                          # Pytest suite (data invariants, KPI math & MySQL syntax)
├── requirements.txt
├── LICENSE
└── .gitignore
```

---

## Quickstart (Windows 10/11)

<details>
<summary><strong>1. Run the Python Data, Analysis & Excel Pipeline</strong></summary>

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python src\generate_dataset.py
python src\clean_data.py
python src\data_validation.py
python src\analysis.py
python src\build_excel_report.py
pytest -v
```

</details>

<details>
<summary><strong>2. Run the MySQL 8.0 Analytical Queries</strong></summary>

Execute [`sql/01_create_database.sql`](sql/01_create_database.sql) through [`sql/08_cohort_analysis.sql`](sql/08_cohort_analysis.sql) sequentially in MySQL 8.0 (`mysql --local-infile=1 -u root -p`). Queries cover `CTEs`, `INNER/LEFT JOIN`, `CASE WHEN`, `RANK()`, `DENSE_RANK()`, `ROW_NUMBER()`, `LAG()`, `OVER(PARTITION BY ...)`, and `NULLIF` zero-division guards.

</details>

<details>
<summary><strong>3. Build the Tableau Public Dashboard & Excel Pivot Slicers</strong></summary>

- **Tableau Public:** Connect to `data/processed/tableau_loan_data.csv` and follow [`dashboards/tableau_dashboard_guide.md`](dashboards/tableau_dashboard_guide.md).
- **Excel:** Open [`excel/loan_analysis_report.xlsx`](excel/loan_analysis_report.xlsx) and follow [`excel/excel_dashboard_guide.md`](excel/excel_dashboard_guide.md) to add 1-click Pivot Table slicers and Power Query auto-refresh.

</details>
