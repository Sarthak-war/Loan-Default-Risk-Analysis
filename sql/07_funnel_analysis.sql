-- ============================================================================
-- 07_funnel_analysis.sql
-- Purpose : Loan Origination Funnel Conversion & Monthly Disbursement Trends
--           with Month-over-Month Growth using LAG() (Sections 5C & 5E).
-- Target  : MySQL 8.0+
--
-- Funnel Formulas:
--   * Approval Conversion Rate (%)             = 100 * Approved / NULLIF(Applications, 0)
--   * Approval-to-Disbursement Conversion (%)  = 100 * Disbursed / NULLIF(Approved, 0)
--   * Overall Application-to-Disbursal (%)     = 100 * Disbursed / NULLIF(Applications, 0)
-- ============================================================================

USE loan_risk_analytics;

-- 1. Overall Origination Funnel Summary
WITH funnel_totals AS (
    SELECT
        COUNT(*)          AS applications_received,
        SUM(is_approved)  AS approved_loans,
        SUM(is_disbursed) AS disbursed_loans,
        ROUND(SUM(loan_amount), 2) AS requested_usd,
        ROUND(SUM(CASE WHEN is_approved = 1 THEN loan_amount ELSE 0 END), 2) AS approved_usd,
        ROUND(SUM(CASE WHEN is_disbursed = 1 THEN funded_amount ELSE 0 END), 2) AS disbursed_usd
    FROM loan_data
)
SELECT
    applications_received,
    approved_loans,
    disbursed_loans,
    applications_received - approved_loans AS rejected_applications,
    approved_loans - disbursed_loans       AS approved_not_disbursed,
    ROUND(100.0 * approved_loans / NULLIF(applications_received, 0), 2) AS approval_conversion_pct,
    ROUND(100.0 * disbursed_loans / NULLIF(approved_loans, 0), 2)       AS approval_to_disbursement_pct,
    ROUND(100.0 * disbursed_loans / NULLIF(applications_received, 0), 2) AS overall_conversion_pct,
    requested_usd,
    approved_usd,
    disbursed_usd
FROM funnel_totals;

-- 2. Funnel Conversion Breakdown by Credit Score Band & Loan Grade
SELECT
    credit_score_band,
    COUNT(*)                                AS applications,
    SUM(is_approved)                        AS approved,
    SUM(is_disbursed)                       AS disbursed,
    ROUND(100.0 * SUM(is_approved) / NULLIF(COUNT(*), 0), 2)        AS approval_rate_pct,
    ROUND(100.0 * SUM(is_disbursed) / NULLIF(SUM(is_approved), 0), 2) AS disb_given_approval_pct,
    ROUND(100.0 * SUM(is_disbursed) / NULLIF(COUNT(*), 0), 2)       AS end_to_end_conversion_pct
FROM loan_data
GROUP BY credit_score_band
ORDER BY approval_rate_pct DESC;

-- 3. Monthly Loan Disbursement Trends & MoM Growth using LAG()
WITH monthly_disb AS (
    SELECT
        DATE_FORMAT(disbursement_date, '%Y-%m') AS disbursement_month,
        COUNT(*)                                AS disbursed_loans,
        ROUND(SUM(funded_amount), 2)            AS monthly_funded_usd,
        ROUND(AVG(interest_rate), 2)            AS avg_rate_pct,
        ROUND(SUM(default_flag) * 100.0 / NULLIF(COUNT(*), 0), 2) AS cohort_default_rate_pct
    FROM loan_data
    WHERE is_disbursed = 1
      AND disbursement_date IS NOT NULL
    GROUP BY DATE_FORMAT(disbursement_date, '%Y-%m')
)
SELECT
    disbursement_month,
    disbursed_loans,
    monthly_funded_usd,
    LAG(monthly_funded_usd) OVER (ORDER BY disbursement_month) AS prev_month_funded_usd,
    ROUND(
        100.0 * (monthly_funded_usd - LAG(monthly_funded_usd) OVER (ORDER BY disbursement_month))
        / NULLIF(LAG(monthly_funded_usd) OVER (ORDER BY disbursement_month), 0),
        2
    ) AS mom_funded_growth_pct,
    ROUND(SUM(monthly_funded_usd) OVER (ORDER BY disbursement_month), 2) AS cumulative_funded_usd,
    avg_rate_pct,
    cohort_default_rate_pct
FROM monthly_disb
ORDER BY disbursement_month;
