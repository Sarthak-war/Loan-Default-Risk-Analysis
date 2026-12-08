-- ============================================================================
-- 06_risk_analysis.sql
-- Purpose : Default Risk Drivers, Grade Rankings, and High-Risk Segment
--           Identification (Sections 5B & 5E).
-- Target  : MySQL 8.0+
-- ============================================================================

USE loan_risk_analytics;

-- 1. Default Rate & Exposure by Loan Grade (with Reference Benchmark JOIN & Ranking)
SELECT
    l.loan_grade,
    r.risk_tier_label,
    r.expected_loss_band,
    COUNT(*)                                AS disbursed_loans,
    SUM(l.default_flag)                     AS default_count,
    ROUND(100.0 * SUM(l.default_flag) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(AVG(l.interest_rate), 2)          AS avg_interest_rate_pct,
    ROUND(SUM(l.funded_amount), 2)          AS funded_usd,
    ROUND(SUM(l.outstanding_balance), 2)    AS outstanding_usd,
    RANK() OVER (ORDER BY SUM(l.default_flag) / NULLIF(COUNT(*), 0) DESC)       AS default_rank,
    DENSE_RANK() OVER (ORDER BY SUM(l.default_flag) / NULLIF(COUNT(*), 0) DESC) AS default_dense_rank
FROM loan_data l
INNER JOIN loan_grade_reference r
    ON l.loan_grade = r.loan_grade
WHERE l.is_disbursed = 1
GROUP BY l.loan_grade, r.risk_tier_label, r.expected_loss_band
ORDER BY l.loan_grade;

-- 2. Default Rate by Borrower Income Band
SELECT
    income_band,
    COUNT(*)                                AS disbursed_loans,
    SUM(default_flag)                       AS default_count,
    ROUND(100.0 * SUM(default_flag) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(AVG(annual_income), 2)            AS avg_annual_income_usd,
    ROUND(AVG(debt_to_income), 4)           AS avg_dti,
    ROUND(SUM(funded_amount), 2)            AS total_funded_usd
FROM loan_data
WHERE is_disbursed = 1
GROUP BY income_band
ORDER BY default_rate_pct DESC;

-- 3. Default Rate by Credit Score Band
SELECT
    credit_score_band,
    COUNT(*)                                AS disbursed_loans,
    SUM(default_flag)                       AS default_count,
    ROUND(100.0 * SUM(default_flag) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(AVG(interest_rate), 2)            AS avg_interest_rate_pct,
    ROUND(SUM(outstanding_balance), 2)      AS outstanding_usd
FROM loan_data
WHERE is_disbursed = 1
GROUP BY credit_score_band
ORDER BY default_rate_pct DESC;

-- 4. Default Rate by Employment Length Bucket
SELECT
    CASE
        WHEN employment_length < 2 THEN '0-1 Years'
        WHEN employment_length < 5 THEN '2-4 Years'
        WHEN employment_length < 10 THEN '5-9 Years'
        ELSE '10+ Years'
    END                                     AS employment_tenure_bucket,
    COUNT(*)                                AS disbursed_loans,
    SUM(default_flag)                       AS default_count,
    ROUND(100.0 * SUM(default_flag) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(AVG(annual_income), 2)            AS avg_income_usd
FROM loan_data
WHERE is_disbursed = 1
GROUP BY employment_tenure_bucket
ORDER BY default_rate_pct DESC;

-- 5. Default Rate by Loan Purpose & Term (Tenure Impact)
SELECT
    loan_purpose,
    term_months,
    COUNT(*)                                AS disbursed_loans,
    SUM(default_flag)                       AS default_count,
    ROUND(100.0 * SUM(default_flag) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    ROUND(AVG(loan_amount), 2)              AS avg_loan_amount_usd
FROM loan_data
WHERE is_disbursed = 1
GROUP BY loan_purpose, term_months
HAVING COUNT(*) >= 50
ORDER BY default_rate_pct DESC;

-- 6. Highest-Risk Borrower Segments (Multi-Dimensional CTE + Window Ranking)
-- Identifies Grade x Income Band x Term combinations with >= 30 disbursed loans
-- and ranks them by default rate to guide enhanced underwriting review.
WITH segment_risk AS (
    SELECT
        loan_grade,
        income_band,
        term_months,
        borrower_risk_category,
        COUNT(*)                            AS disbursed_loans,
        SUM(default_flag)                   AS defaults,
        ROUND(100.0 * SUM(default_flag) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
        ROUND(SUM(funded_amount), 2)        AS total_funded_usd,
        ROUND(SUM(outstanding_balance), 2)  AS total_outstanding_usd
    FROM loan_data
    WHERE is_disbursed = 1
    GROUP BY loan_grade, income_band, term_months, borrower_risk_category
    HAVING COUNT(*) >= 30
)
SELECT
    loan_grade,
    income_band,
    term_months,
    borrower_risk_category,
    disbursed_loans,
    defaults,
    default_rate_pct,
    total_funded_usd,
    total_outstanding_usd,
    ROW_NUMBER() OVER (ORDER BY default_rate_pct DESC, total_funded_usd DESC) AS risk_priority_rank
FROM segment_risk
ORDER BY risk_priority_rank
LIMIT 15;
