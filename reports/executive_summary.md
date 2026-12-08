# Executive Summary — Loan Default Risk & Funnel Analysis

**Portfolio Scope:** 12,500 Consumer Loan Applications | 11,387 Disbursed Loans | $233.39M Funded Volume  
**Data Disclosure:** Analysis is based on a reproducible **synthetic** dataset (`seed = 42`, snapshot date `2026-11-30`) modeled on LendingClub's public schema because the raw Kaggle CSV was not present locally.

---

## Headline Portfolio Scorecard

| Metric | Result | Benchmark / Context |
| :--- | :--- | :--- |
| **Total Applications Received** | **12,500** | $253.56M total requested volume |
| **Approved Loans** | **11,782** | **94.26%** approval conversion rate |
| **Disbursed Loans** | **11,387** | **96.65%** approval-to-disbursement (**91.10%** end-to-end) |
| **Total Funded / Issued Amount** | **$233,390,750** | Average disbursed loan: **$20,496** |
| **Total Collected Payments** | **$176,458,181** | **75.61%** portfolio collection efficiency |
| **Total Outstanding Balance** | **$96,568,584** | Active (`Current`/`Late`) + unpaid `Charged Off` principal |
| **Portfolio Default Rate** | **16.25%** | **1,850** Charged Off loans; avg interest rate **14.86%** |

---

## Top 4 Strategic Findings

1. **Severe Risk Concentration in Sub-Prime Grades (E–G):** While Grades A and B account for **46.7%** of disbursed loans (`5,323` loans) with default rates of **1.30%** and **3.10%**, Grades E, F, and G (`22.5%` of loans) experience **33.40%**, **50.62%**, and **64.09%** default rates — generating **66.0% of all portfolio defaults**.
2. **Income & Credit Score Drive Nonlinear Default Jumps:** Low-income borrowers (`<$40K`) default at **30.89%** versus **5.02%** for high-income (`$100K+`) borrowers. Similarly, `Poor (<620)` credit scores default at **60.00%** compared to **8.20%** in the `Good (670–739)` tier.
3. **Rule-Based Risk Segmentation Isolates 72.8% of Defaults:** Segmenting borrowers via application-time credit score, DTI, grade, and term identifies a **High Risk** tier (`3,186` loans, **42.28%** default rate) versus **Medium Risk** (**12.77%**) and **Low Risk** (**1.67%**).
4. **Geographic & Tenure Exposure:** Top 5 states (**CA, TX, NY, FL, IL**) hold **$98.67M** (**42.3%**) of total funded volume. Longer **60-month** loans exhibit higher default rates (**17.21%** vs. **15.90%**) and lower collection efficiency (**64.02%** vs. **80.36%**) than **36-month** loans.

---

## Priority Recommendations

- **Underwriting Tightening:** Enforce stricter DTI caps (`<= 0.35`) and mandatory income verification for Grade E–G and `<670` credit-score applicants.
- **Tenure Guardrails:** Limit 60-month terms for High-Risk borrowers to accelerate principal amortization and reduce loss-given-default.
- **Funnel Recovery:** Target the **395** approved-but-undisbursed applicants with lower-APR 36-month counteroffers to improve origination yield without adding credit risk.
