-- ============================================================================
-- 02_create_tables.sql
-- Purpose : Define normalized schema for raw staging, cleaned analytical
--           loan records, and reference dimension tables (grades & US regions).
-- Target  : MySQL 8.0+
-- ============================================================================

USE loan_risk_analytics;

-- Drop existing objects in dependency order for idempotent re-runs
DROP TABLE IF EXISTS loan_data;
DROP TABLE IF EXISTS loan_data_staging;
DROP TABLE IF EXISTS loan_grade_reference;
DROP TABLE IF EXISTS state_region_dim;

-- ----------------------------------------------------------------------------
-- Reference Table 1: Loan Grade Underwriting Tiers
-- Used for benchmark comparison and INNER/LEFT JOIN enrichment queries.
-- ----------------------------------------------------------------------------
CREATE TABLE loan_grade_reference (
    loan_grade          CHAR(1)         NOT NULL,
    risk_tier_label     VARCHAR(30)     NOT NULL,
    target_rate_min     DECIMAL(5,2)    NOT NULL,
    target_rate_max     DECIMAL(5,2)    NOT NULL,
    expected_loss_band  VARCHAR(25)     NOT NULL,
    PRIMARY KEY (loan_grade)
) ENGINE=InnoDB;

INSERT INTO loan_grade_reference (loan_grade, risk_tier_label, target_rate_min, target_rate_max, expected_loss_band) VALUES
('A', 'Prime',              5.00,  9.50,  'Very Low (0-4%)'),
('B', 'Near Prime',         9.00, 13.50,  'Low (4-8%)'),
('C', 'Standard',          13.00, 17.00,  'Moderate (8-14%)'),
('D', 'Sub-Standard',      16.50, 21.00,  'Elevated (14-22%)'),
('E', 'High Risk',         20.50, 24.50,  'High (22-30%)'),
('F', 'Very High Risk',    24.00, 28.00,  'Severe (30-40%)'),
('G', 'Distressed',        27.00, 30.00,  'Critical (40%+)');

-- ----------------------------------------------------------------------------
-- Reference Table 2: US State to Census Region Mapping
-- ----------------------------------------------------------------------------
CREATE TABLE state_region_dim (
    state_code      CHAR(2)         NOT NULL,
    state_name      VARCHAR(40)     NOT NULL,
    us_region       VARCHAR(20)     NOT NULL,
    PRIMARY KEY (state_code)
) ENGINE=InnoDB;

INSERT INTO state_region_dim (state_code, state_name, us_region) VALUES
('CA', 'California',     'West'),
('TX', 'Texas',          'South'),
('NY', 'New York',       'Northeast'),
('FL', 'Florida',        'South'),
('IL', 'Illinois',       'Midwest'),
('PA', 'Pennsylvania',   'Northeast'),
('OH', 'Ohio',           'Midwest'),
('GA', 'Georgia',        'South'),
('NC', 'North Carolina', 'South'),
('MI', 'Michigan',       'Midwest'),
('NJ', 'New Jersey',     'Northeast'),
('VA', 'Virginia',       'South'),
('WA', 'Washington',     'West'),
('AZ', 'Arizona',        'West'),
('MA', 'Massachusetts',  'Northeast'),
('TN', 'Tennessee',      'South'),
('IN', 'Indiana',        'Midwest'),
('MO', 'Missouri',       'Midwest'),
('MD', 'Maryland',       'South'),
('CO', 'Colorado',       'West'),
('WI', 'Wisconsin',      'Midwest'),
('MN', 'Minnesota',      'Midwest'),
('SC', 'South Carolina', 'South'),
('AL', 'Alabama',        'South'),
('LA', 'Louisiana',      'South'),
('KY', 'Kentucky',       'South'),
('OR', 'Oregon',         'West'),
('OK', 'Oklahoma',       'South'),
('CT', 'Connecticut',    'Northeast'),
('NV', 'Nevada',         'West');

-- ----------------------------------------------------------------------------
-- Staging Table: Raw CSV Landing Table (all text/nullable before cleaning)
-- ----------------------------------------------------------------------------
CREATE TABLE loan_data_staging (
    loan_id                 BIGINT          NULL,
    member_id               BIGINT          NULL,
    loan_amount             DECIMAL(12,2)   NULL,
    funded_amount           DECIMAL(12,2)   NULL,
    annual_income           DECIMAL(12,2)   NULL,
    employment_length       DECIMAL(5,1)    NULL,
    home_ownership          VARCHAR(30)     NULL,
    loan_grade              VARCHAR(10)     NULL,
    loan_purpose            VARCHAR(60)     NULL,
    interest_rate           DECIMAL(5,2)    NULL,
    term_months             INT             NULL,
    debt_to_income          DECIMAL(6,4)    NULL,
    credit_score            INT             NULL,
    application_date        VARCHAR(20)     NULL,
    approval_date           VARCHAR(20)     NULL,
    disbursement_date       VARCHAR(20)     NULL,
    first_payment_date      VARCHAR(20)     NULL,
    last_payment_date       VARCHAR(20)     NULL,
    loan_status             VARCHAR(40)     NULL,
    total_payment           DECIMAL(12,2)   NULL,
    outstanding_balance     DECIMAL(12,2)   NULL,
    default_flag            TINYINT         NULL,
    state                   VARCHAR(10)     NULL,
    verification_status     VARCHAR(40)     NULL,
    installment_amount      DECIMAL(10,2)   NULL
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- Production Analytical Table: loan_data
-- Enforces primary keys, foreign keys, and MySQL 8.0 CHECK constraints.
-- ----------------------------------------------------------------------------
CREATE TABLE loan_data (
    loan_id                 BIGINT          NOT NULL,
    member_id               BIGINT          NOT NULL,
    loan_amount             DECIMAL(12,2)   NOT NULL,
    funded_amount           DECIMAL(12,2)   NOT NULL DEFAULT 0.00,
    annual_income           DECIMAL(12,2)   NOT NULL,
    employment_length       TINYINT         NOT NULL,
    home_ownership          VARCHAR(20)     NOT NULL,
    loan_grade              CHAR(1)         NOT NULL,
    loan_purpose            VARCHAR(50)     NOT NULL,
    interest_rate           DECIMAL(5,2)    NOT NULL,
    term_months             SMALLINT        NOT NULL,
    debt_to_income          DECIMAL(6,4)    NOT NULL,
    credit_score            SMALLINT        NOT NULL,
    application_date        DATE            NOT NULL,
    approval_date           DATE            NULL,
    disbursement_date       DATE            NULL,
    first_payment_date      DATE            NULL,
    last_payment_date       DATE            NULL,
    loan_status             VARCHAR(30)     NULL,
    total_payment           DECIMAL(12,2)   NOT NULL DEFAULT 0.00,
    outstanding_balance     DECIMAL(12,2)   NOT NULL DEFAULT 0.00,
    default_flag            TINYINT(1)      NOT NULL DEFAULT 0,
    state                   CHAR(2)         NOT NULL,
    verification_status     VARCHAR(30)     NOT NULL,
    installment_amount      DECIMAL(10,2)   NOT NULL DEFAULT 0.00,
    -- Derived analytical attributes populated during SQL cleaning
    is_approved             TINYINT(1)      NOT NULL DEFAULT 0,
    is_disbursed            TINYINT(1)      NOT NULL DEFAULT 0,
    income_band             VARCHAR(35)     NULL,
    credit_score_band       VARCHAR(30)     NULL,
    borrower_risk_category  VARCHAR(20)     NULL,

    CONSTRAINT pk_loan_data PRIMARY KEY (loan_id),
    CONSTRAINT fk_loan_grade FOREIGN KEY (loan_grade) REFERENCES loan_grade_reference (loan_grade),
    CONSTRAINT fk_loan_state FOREIGN KEY (state) REFERENCES state_region_dim (state_code),
    CONSTRAINT chk_loan_amount CHECK (loan_amount BETWEEN 5000.00 AND 50000.00),
    CONSTRAINT chk_funded_le_loan CHECK (funded_amount >= 0.00 AND funded_amount <= loan_amount),
    CONSTRAINT chk_annual_income CHECK (annual_income BETWEEN 15000.00 AND 200000.00),
    CONSTRAINT chk_interest_rate CHECK (interest_rate BETWEEN 5.00 AND 30.00),
    CONSTRAINT chk_term_months CHECK (term_months IN (36, 60)),
    CONSTRAINT chk_dti CHECK (debt_to_income BETWEEN 0.0500 AND 0.6000),
    CONSTRAINT chk_credit_score CHECK (credit_score BETWEEN 550 AND 850),
    CONSTRAINT chk_default_flag CHECK (default_flag IN (0, 1))
) ENGINE=InnoDB;

CREATE INDEX idx_loan_app_date      ON loan_data (application_date);
CREATE INDEX idx_loan_disb_date     ON loan_data (disbursement_date);
CREATE INDEX idx_loan_grade_status  ON loan_data (loan_grade, loan_status);
CREATE INDEX idx_loan_state         ON loan_data (state);
