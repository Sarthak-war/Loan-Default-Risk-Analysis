-- ============================================================================
-- 03_data_import.sql
-- Purpose : Bulk import raw synthetic CSV into loan_data_staging using
--           MySQL 8.0 LOAD DATA LOCAL INFILE (Windows-compatible paths).
-- Target  : MySQL 8.0+
--
-- Prerequisites on Windows MySQL 8.0:
--   1. Start client with: mysql --local-infile=1 -u root -p
--   2. Or enable on server: SET GLOBAL local_infile = 1;
--   3. Replace the path below with your local repository path if different.
-- ============================================================================

USE loan_risk_analytics;

TRUNCATE TABLE loan_data_staging;

LOAD DATA LOCAL INFILE 'C:/Users/keshe/.gemini/antigravity/scratch/Loan-Default-Risk-Analysis/data/raw/synthetic_loan_applications.csv'
INTO TABLE loan_data_staging
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(
    loan_id,
    member_id,
    loan_amount,
    funded_amount,
    annual_income,
    @v_employment_length,
    home_ownership,
    loan_grade,
    loan_purpose,
    interest_rate,
    term_months,
    debt_to_income,
    credit_score,
    application_date,
    @v_approval_date,
    @v_disbursement_date,
    @v_first_payment_date,
    @v_last_payment_date,
    @v_loan_status,
    total_payment,
    outstanding_balance,
    default_flag,
    state,
    verification_status,
    installment_amount
)
SET
    employment_length  = NULLIF(TRIM(@v_employment_length), ''),
    approval_date      = NULLIF(TRIM(@v_approval_date), ''),
    disbursement_date  = NULLIF(TRIM(@v_disbursement_date), ''),
    first_payment_date = NULLIF(TRIM(@v_first_payment_date), ''),
    last_payment_date  = NULLIF(TRIM(@v_last_payment_date), ''),
    loan_status        = NULLIF(TRIM(REPLACE(@v_loan_status, '\r', '')), '');

-- Verify raw staging row count
SELECT
    COUNT(*)                AS raw_rows_loaded,
    COUNT(DISTINCT loan_id) AS distinct_loan_ids
FROM loan_data_staging;
