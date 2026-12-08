-- ============================================================================
-- 08_cohort_analysis.sql
-- Purpose : Monthly Disbursement Cohort Repayment & Seasoning Analysis
--           (Section 5E & Section 7).
-- Target  : MySQL 8.0+
--
-- Methodology Note:
--   Cohorts are grouped by disbursement month (YYYY-MM). Cumulative collection
--   efficiency and default rates are compared alongside average cohort age
--   (months seasoned as of snapshot date 2026-11-30) to prevent misleading
--   comparisons between mature 2024 cohorts and immature 2025/2026 cohorts.
-- ============================================================================

USE loan_risk_analytics;

-- 1. Monthly Disbursement Cohort Performance & Seasoning Summary
WITH cohort_base AS (
    SELECT
        DATE_FORMAT(disbursement_date, '%Y-%m') AS cohort_month,
        loan_id,
        funded_amount,
        total_payment,
        outstanding_balance,
        default_flag,
        loan_status,
        TIMESTAMPDIFF(MONTH, disbursement_date, '2026-11-30') AS months_seasoned,
        TIMESTAMPDIFF(MONTH, disbursement_date, last_payment_date) AS active_repayment_months
    FROM loan_data
    WHERE is_disbursed = 1
      AND disbursement_date IS NOT NULL
)
SELECT
    cohort_month,
    COUNT(*)                                AS cohort_loans,
    ROUND(AVG(months_seasoned), 1)          AS avg_months_seasoned,
    ROUND(SUM(funded_amount), 2)            AS cohort_funded_usd,
    ROUND(SUM(total_payment), 2)            AS cohort_collected_usd,
    ROUND(SUM(outstanding_balance), 2)      AS cohort_outstanding_usd,
    ROUND(100.0 * SUM(total_payment) / NULLIF(SUM(funded_amount), 0), 2) AS collection_efficiency_pct,
    SUM(CASE WHEN loan_status = 'Fully Paid' THEN 1 ELSE 0 END) AS fully_paid_count,
    SUM(default_flag)                       AS charged_off_count,
    ROUND(100.0 * SUM(default_flag) / NULLIF(COUNT(*), 0), 2) AS cohort_default_rate_pct,
    LAG(ROUND(100.0 * SUM(total_payment) / NULLIF(SUM(funded_amount), 0), 2))
        OVER (ORDER BY cohort_month)        AS prev_cohort_collection_pct
FROM cohort_base
GROUP BY cohort_month
ORDER BY cohort_month;

-- 2. Cohort Repayment Retention by Active Repayment Tenure Bucket
WITH cohort_tenure AS (
    SELECT
        DATE_FORMAT(disbursement_date, '%Y-%m') AS cohort_month,
        CASE
            WHEN TIMESTAMPDIFF(MONTH, disbursement_date, last_payment_date) <= 3  THEN '00-03 Months'
            WHEN TIMESTAMPDIFF(MONTH, disbursement_date, last_payment_date) <= 6  THEN '04-06 Months'
            WHEN TIMESTAMPDIFF(MONTH, disbursement_date, last_payment_date) <= 12 THEN '07-12 Months'
            WHEN TIMESTAMPDIFF(MONTH, disbursement_date, last_payment_date) <= 18 THEN '13-18 Months'
            ELSE '19+ Months'
        END AS repayment_tenure_band,
        funded_amount,
        total_payment,
        default_flag
    FROM loan_data
    WHERE is_disbursed = 1
      AND disbursement_date IS NOT NULL
      AND last_payment_date IS NOT NULL
)
SELECT
    cohort_month,
    repayment_tenure_band,
    COUNT(*)                                AS loan_count,
    ROUND(SUM(total_payment), 2)            AS collected_usd,
    ROUND(100.0 * SUM(total_payment) / NULLIF(SUM(funded_amount), 0), 2) AS collected_to_funded_pct,
    ROUND(100.0 * SUM(default_flag) / NULLIF(COUNT(*), 0), 2) AS segment_default_rate_pct
FROM cohort_tenure
GROUP BY cohort_month, repayment_tenure_band
ORDER BY cohort_month, repayment_tenure_band;
