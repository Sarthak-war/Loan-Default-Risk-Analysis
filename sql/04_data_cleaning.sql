-- ============================================================================
-- 04_data_cleaning.sql
-- Purpose : Deduplicate raw staging rows, impute missing employment_length,
--           standardize text fields, validate financial invariants, derive
--           analytical bands, and load clean records into loan_data.
-- Target  : MySQL 8.0+
-- ============================================================================

USE loan_risk_analytics;

TRUNCATE TABLE loan_data;

-- Step 1: Audit duplicate loan_id rows and missing values in staging
SELECT
    COUNT(*) - COUNT(DISTINCT loan_id)                  AS duplicate_loan_ids,
    SUM(CASE WHEN employment_length IS NULL THEN 1 ELSE 0 END) AS missing_employment_length,
    SUM(CASE WHEN approval_date IS NULL THEN 1 ELSE 0 END)     AS unapproved_applications,
    SUM(CASE WHEN disbursement_date IS NULL THEN 1 ELSE 0 END) AS undisbursed_applications
FROM loan_data_staging;

-- Step 2: Deduplicate using ROW_NUMBER() OVER (PARTITION BY loan_id),
-- impute missing employment_length using grade-level average rounded,
-- enforce financial business rules, and insert into loan_data.
WITH ranked_staging AS (
    SELECT
        s.*,
        ROW_NUMBER() OVER (PARTITION BY s.loan_id ORDER BY s.application_date ASC) AS rn
    FROM loan_data_staging s
    WHERE s.loan_id IS NOT NULL
),
deduplicated AS (
    SELECT *
    FROM ranked_staging
    WHERE rn = 1
),
grade_emp_avg AS (
    SELECT
        TRIM(loan_grade) AS clean_grade,
        ROUND(AVG(employment_length), 0) AS avg_emp_len
    FROM deduplicated
    WHERE employment_length IS NOT NULL
    GROUP BY TRIM(loan_grade)
)
INSERT INTO loan_data (
    loan_id,
    member_id,
    loan_amount,
    funded_amount,
    annual_income,
    employment_length,
    home_ownership,
    loan_grade,
    loan_purpose,
    interest_rate,
    term_months,
    debt_to_income,
    credit_score,
    application_date,
    approval_date,
    disbursement_date,
    first_payment_date,
    last_payment_date,
    loan_status,
    total_payment,
    outstanding_balance,
    default_flag,
    state,
    verification_status,
    installment_amount,
    is_approved,
    is_disbursed,
    income_band,
    credit_score_band,
    borrower_risk_category
)
SELECT
    d.loan_id,
    d.member_id,
    d.loan_amount,
    CASE
        WHEN d.disbursement_date IS NULL THEN 0.00
        ELSE LEAST(COALESCE(d.funded_amount, 0.00), d.loan_amount)
    END AS funded_amount,
    d.annual_income,
    CAST(COALESCE(d.employment_length, g.avg_emp_len, 5) AS UNSIGNED) AS employment_length,
    UPPER(TRIM(d.home_ownership)) AS home_ownership,
    UPPER(TRIM(d.loan_grade)) AS loan_grade,
    TRIM(d.loan_purpose) AS loan_purpose,
    d.interest_rate,
    d.term_months,
    d.debt_to_income,
    d.credit_score,
    STR_TO_DATE(TRIM(d.application_date), '%Y-%m-%d') AS application_date,
    STR_TO_DATE(NULLIF(TRIM(d.approval_date), ''), '%Y-%m-%d') AS approval_date,
    STR_TO_DATE(NULLIF(TRIM(d.disbursement_date), ''), '%Y-%m-%d') AS disbursement_date,
    STR_TO_DATE(NULLIF(TRIM(d.first_payment_date), ''), '%Y-%m-%d') AS first_payment_date,
    STR_TO_DATE(NULLIF(TRIM(d.last_payment_date), ''), '%Y-%m-%d') AS last_payment_date,
    NULLIF(TRIM(d.loan_status), '') AS loan_status,
    CASE
        WHEN d.disbursement_date IS NULL THEN 0.00
        ELSE COALESCE(d.total_payment, 0.00)
    END AS total_payment,
    CASE
        WHEN d.disbursement_date IS NULL THEN 0.00
        WHEN TRIM(d.loan_status) = 'Fully Paid' THEN 0.00
        ELSE COALESCE(d.outstanding_balance, 0.00)
    END AS outstanding_balance,
    CASE
        WHEN TRIM(d.loan_status) = 'Charged Off' THEN 1
        ELSE 0
    END AS default_flag,
    UPPER(TRIM(d.state)) AS state,
    TRIM(d.verification_status) AS verification_status,
    CASE
        WHEN d.disbursement_date IS NULL THEN 0.00
        ELSE COALESCE(d.installment_amount, 0.00)
    END AS installment_amount,
    CASE WHEN d.approval_date IS NOT NULL THEN 1 ELSE 0 END AS is_approved,
    CASE WHEN d.disbursement_date IS NOT NULL AND COALESCE(d.funded_amount, 0) > 0 THEN 1 ELSE 0 END AS is_disbursed,
    CASE
        WHEN d.annual_income < 40000 THEN 'Low (<$40K)'
        WHEN d.annual_income < 65000 THEN 'Lower-Middle ($40K-$65K)'
        WHEN d.annual_income < 100000 THEN 'Upper-Middle ($65K-$100K)'
        ELSE 'High ($100K+)'
    END AS income_band,
    CASE
        WHEN d.credit_score < 620 THEN 'Poor (<620)'
        WHEN d.credit_score < 670 THEN 'Fair (620-669)'
        WHEN d.credit_score < 740 THEN 'Good (670-739)'
        WHEN d.credit_score < 800 THEN 'Very Good (740-799)'
        ELSE 'Excellent (800+)'
    END AS credit_score_band,
    CASE
        WHEN (
            (CASE WHEN d.credit_score < 640 THEN 3 WHEN d.credit_score < 700 THEN 2 WHEN d.credit_score < 750 THEN 1 ELSE 0 END)
            + (CASE WHEN d.debt_to_income >= 0.35 THEN 2 WHEN d.debt_to_income >= 0.22 THEN 1 ELSE 0 END)
            + (CASE WHEN UPPER(TRIM(d.loan_grade)) IN ('E', 'F', 'G') THEN 2 WHEN UPPER(TRIM(d.loan_grade)) IN ('C', 'D') THEN 1 ELSE 0 END)
            + (CASE WHEN d.term_months = 60 THEN 1 ELSE 0 END)
        ) >= 5 THEN 'High Risk'
        WHEN (
            (CASE WHEN d.credit_score < 640 THEN 3 WHEN d.credit_score < 700 THEN 2 WHEN d.credit_score < 750 THEN 1 ELSE 0 END)
            + (CASE WHEN d.debt_to_income >= 0.35 THEN 2 WHEN d.debt_to_income >= 0.22 THEN 1 ELSE 0 END)
            + (CASE WHEN UPPER(TRIM(d.loan_grade)) IN ('E', 'F', 'G') THEN 2 WHEN UPPER(TRIM(d.loan_grade)) IN ('C', 'D') THEN 1 ELSE 0 END)
            + (CASE WHEN d.term_months = 60 THEN 1 ELSE 0 END)
        ) >= 3 THEN 'Medium Risk'
        ELSE 'Low Risk'
    END AS borrower_risk_category
FROM deduplicated d
LEFT JOIN grade_emp_avg g
    ON UPPER(TRIM(d.loan_grade)) = g.clean_grade;

-- Step 3: Post-load data integrity verification
SELECT
    COUNT(*)                                                                AS clean_row_count,
    SUM(CASE WHEN funded_amount > loan_amount THEN 1 ELSE 0 END)            AS invalid_funded_gt_loan,
    SUM(CASE WHEN loan_status = 'Fully Paid' AND outstanding_balance <> 0 THEN 1 ELSE 0 END) AS paid_with_balance,
    SUM(CASE WHEN loan_status = 'Charged Off' AND default_flag <> 1 THEN 1 ELSE 0 END)       AS chargeoff_flag_mismatch,
    SUM(CASE WHEN loan_status IN ('Current', 'Late') AND default_flag = 1 THEN 1 ELSE 0 END) AS active_marked_default
FROM loan_data;
