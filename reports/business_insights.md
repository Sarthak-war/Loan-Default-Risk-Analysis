# Detailed Business Insights & Risk Analysis Report

> **Synthetic Data Notice:** Because the historical LendingClub Kaggle CSV was not present in `data/raw/`, all metrics in this report are computed from the reproducible **synthetic** dataset (`synthetic_loan_applications.csv`, `seed = 42`, snapshot date `2026-11-30`). These figures demonstrate analytical methodology and portfolio insights on simulated data and are **not** presented as historical LendingClub performance.

---

## 1. Executive Answers to the 13 Core Business Questions

| # | Business Question | Verified Portfolio Finding (Synthetic Dataset) |
| :- | :--- | :--- |
| 1 | **Total loan amount issued (disbursed)** | **$233,390,750.00** funded across 11,387 loans (out of $253,557,750.00 requested) |
| 2 | **Total loan applications received** | **12,500** unique loan applications (after deduplicating 25 raw duplicate rows) |
| 3 | **Total loans approved** | **11,782** approved applications (**94.26%** approval rate; 718 declined) |
| 4 | **Total approved loans actually disbursed** | **11,387** disbursed loans (395 approved applications withdrew before funding) |
| 5 | **Approval-to-disbursement conversion rate** | **96.65%** (**91.10%** overall application-to-disbursement conversion) |
| 6 | **Percentage of borrowers who defaulted** | **16.25%** (**1,850** Charged Off loans out of 11,387 disbursed loans) |
| 7 | **Loan grades with highest default rates** | **Grade G (64.09%)**, **Grade F (50.62%)**, **Grade E (33.40%)** vs. Grade A (**1.30%**) |
| 8 | **Income groups with higher default risk** | **Low (<$40K): 30.89%**, **Lower-Middle ($40K–$65K): 19.90%** vs. High ($100K+): **5.02%** |
| 9 | **Impact of loan tenure on default probability** | **60-month** loans default at **17.21%** vs. **15.90%** for **36-month** loans |
| 10 | **States with highest loan exposure** | **CA ($28.76M)**, **TX ($22.04M)**, **NY ($19.40M)**, **FL ($17.84M)**, **IL ($10.63M)** |
| 11 | **Total outstanding loan amount** | **$96,568,584.00** remaining across active (`Current`/`Late`) and `Charged Off` loans |
| 12 | **Borrower repayment & collection efficiency** | **75.61%** overall (**$176.46M** collected / **$233.39M** funded); **94%–100.5%** on mature Q1–Q2 2024 cohorts |
| 13 | **Segments requiring additional credit-risk review** | **High Risk** tier (**42.28%** default rate): Grades E–G, Credit Score `<670`, Low Income `<$40K`, Small Business/Medical, 60m tenure |

---

## 2. Origination Funnel Analysis

![Loan Application Funnel](figures/12_loan_application_funnel.png)

- **Stage 1 -> Stage 2 (Underwriting Decision):** Out of **12,500** applications ($253.56M requested), **11,782** were approved (**94.26%**), filtering out **718** high-DTI / sub-threshold credit applications.
- **Stage 2 -> Stage 3 (Funding & Acceptance):** Out of **11,782** approved applications, **11,387** were disbursed (**96.65%** conversion), with **395** drop-offs occurring predominantly among higher-APR offers where borrowers declined quoted terms.
- **Partial Funding:** Disbursed `funded_amount` averages **$20,496.25** per loan (`<= loan_amount` across 100% of records).

---

## 3. Credit Risk & Default Drivers

### 3.1 Loan Grade Performance

![Default Rate by Grade](figures/03_default_rate_by_grade.png)

| Loan Grade | Disbursed Loans | Defaults | Default Rate | Avg Interest Rate | Avg Credit Score | Funded ($M) | Outstanding ($M) | Collection Eff. |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **A** | 3,616 | 47 | **1.30%** | 7.63% | 749.3 | $87.18M | $32.07M | 73.00% |
| **B** | 1,707 | 53 | **3.10%** | 11.10% | 708.2 | $35.57M | $13.33M | 76.79% |
| **C** | 1,947 | 205 | **10.53%** | 14.83% | 689.2 | $38.28M | $15.54M | 78.27% |
| **D** | 1,557 | 324 | **20.81%** | 18.63% | 668.2 | $28.76M | $12.41M | 80.08% |
| **E** | 1,051 | 351 | **33.40%** | 22.43% | 650.9 | $18.67M | $9.30M | 76.61% |
| **F** | 721 | 365 | **50.62%** | 25.99% | 633.4 | $12.02M | $6.41M | 74.68% |
| **G** | 788 | 505 | **64.09%** | 28.57% | 609.5 | $12.90M | $7.51M | 71.48% |

**Key Observation:** Grades **E, F, and G** represent **22.5%** of disbursed loans (`2,560 / 11,387`) and **18.7%** of funded dollars (`$43.60M`), yet account for **66.0%** of all defaults (`1,221 / 1,850`).

### 3.2 Income Band & Credit Score Effects

![Default Rate by Income](figures/04_default_rate_by_income_band.png)
![Default Rate by Credit Score](figures/06_default_rate_by_credit_score.png)

- **Income Gradient:** Borrowers earning **<$40K** default at **30.89%** — **6.15x** the rate of **High ($100K+)** earners (**5.02%**) and **2.69x** the rate of **Upper-Middle ($65K–$100K)** borrowers (**11.49%**).
- **Credit Score Stratification:** **Poor (<620)** borrowers exhibit a **60.00%** default rate and **Fair (620–669)** borrowers default at **32.50%**, dropping sharply to **8.20%** for **Good (670–739)**, **1.39%** for **Very Good (740–799)**, and **0.41%** for **Excellent (800+)**.

### 3.3 Loan Purpose & Tenure

- **Purpose:** **Small Business** (**20.83%**) and **Medical** (**18.96%**) loans carry the highest default risk, whereas **Home Improvement** (**14.77%**) and **Credit Card** (**15.50%**) perform better than the 16.25% portfolio average.
- **Tenure:** **60-month** loans show higher default risk (**17.21%**) and lower cumulative collection efficiency (**64.02%**) than **36-month** loans (**15.90%** default rate, **80.36%** collection efficiency), reflecting longer exposure to borrower income shocks and slower principal paydown.

---

## 4. Borrower Risk Segmentation (Analytical Heuristic)

Using transparent application-time underwriting rules (credit score, DTI, loan grade, and term — *not* a production ML credit-scoring model):

| Risk Segment | Disbursed Loans | Share of Loans | Funded Volume | Default Count | Default Rate | Outstanding Balance |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Low Risk** | 4,903 | 43.06% | $113.32M | 82 | **1.67%** | $40.80M |
| **Medium Risk** | 3,298 | 28.96% | $64.15M | 421 | **12.77%** | $25.99M |
| **High Risk** | 3,186 | 27.98% | $55.92M | 1,347 | **42.28%** | $29.77M |

Nearly **72.8% of all portfolio defaults (`1,347 / 1,850`)** are concentrated in the **High Risk** segment.

---

## 5. Cohort Analysis & Seasoning Limitations

![Cohort Repayment Heatmap](figures/11_cohort_repayment_heatmap.png)

- Early cohorts (`2024-01` through `2024-06`, aged 29–34 months as of `2026-11-30`) have achieved **91.0%–100.5%** cumulative collection efficiency and stabilized near **18.0%–21.4%** default rates.
- Recent cohorts (`2025-11` through `2026-01`, aged 10–12 months) display lower observed default rates (**6.8%–11.5%**) and lower collection efficiency (**30.6%–57.5%**) **solely because they are unseasoned (right-censored)**. Credit policy changes must benchmark cohorts at equal seasoning milestones (`M6`, `M12`, `M18`) rather than raw snapshot totals.

---

## 6. Actionable Underwriting & Portfolio Recommendations

1. **Tighten Subprime Gatekeeping (Grades F–G & Credit Score <620):** Require manual income/employment verification and cap DTI at `<= 0.35` for Grade F/G or `<620` credit score applicants (currently driving 50.6%–64.1% default rates).
2. **Cap 60-Month Tenure for High-Risk Tiers:** Restrict 60-month terms to `Low Risk` and `Medium Risk` segments (or Grades A–D), steering `High Risk` borrowers toward 36-month amortizing schedules to accelerate principal recovery.
3. **Enhanced Small Business & Medical Underwriting:** Introduce secondary cash-flow / debt-service checks for **Small Business** (20.83% default) and **Medical** (18.96% default) applications above $20,000.
4. **Reduce Approved-to-Disbursed Drop-Off (395 Loans):** Deploy automated follow-up offers (e.g., 36-month lower-APR alternative quotes) for approved Grade C–E applicants who stall prior to disbursement.
