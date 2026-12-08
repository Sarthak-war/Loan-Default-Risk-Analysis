-- ============================================================================
-- 05_business_kpis.sql
-- Purpose : Executive Portfolio & Financial Performance KPIs (Sections 5A & 5D).
-- Target  : MySQL 8.0+
--
-- KPI Definitions:
--   * Total Applications          = COUNT(loan_id)
--   * Total Approved Loans        = SUM(is_approved)
--   * Total Disbursed Loans       = SUM(is_disbursed)
--   * Total Funded Volume         = SUM(CASE WHEN is_disbursed = 1 THEN funded_amount ELSE 0 END)
--   * Average Disbursed Loan      = AVG(CASE WHEN is_disbursed = 1 THEN funded_amount END)
--   * Total Collected Amount      = SUM(CASE WHEN is_disbursed = 1 THEN total_payment ELSE 0 END)
--   * Total Outstanding Balance   = SUM(CASE WHEN is_disbursed = 1 THEN outstanding_balance ELSE 0 END)
--   * Collection Efficiency (%)   = 100 * Total Collected / NULLIF(Total Funded, 0)
--   * Portfolio Default Rate (%)  = 100 * SUM(default_flag) / NULLIF(SUM(is_disbursed), 0)
-- ============================================================================

USE loan_risk_analytics;

-- 1. Executive Portfolio Summary (Overall Loan & Financial Performance)
SELECT
    COUNT(*)                                                                AS total_applications,
    SUM(is_approved)                                                        AS total_approved_loans,
    SUM(is_disbursed)                                                       AS total_disbursed_loans,
    ROUND(SUM(loan_amount), 2)                                              AS total_requested_usd,
    ROUND(SUM(CASE WHEN is_disbursed = 1 THEN funded_amount ELSE 0 END), 2) AS total_funded_usd,
    ROUND(AVG(CASE WHEN is_disbursed = 1 THEN funded_amount END), 2)        AS avg_disbursed_loan_usd,
    ROUND(SUM(CASE WHEN is_disbursed = 1 THEN total_payment ELSE 0 END), 2) AS total_collected_usd,
    ROUND(SUM(CASE WHEN is_disbursed = 1 THEN outstanding_balance ELSE 0 END), 2) AS total_outstanding_usd,
    ROUND(
        100.0 * SUM(CASE WHEN is_disbursed = 1 THEN total_payment ELSE 0 END)
        / NULLIF(SUM(CASE WHEN is_disbursed = 1 THEN funded_amount ELSE 0 END), 0),
        2
    )                                                                       AS collection_efficiency_pct,
    SUM(CASE WHEN is_disbursed = 1 THEN default_flag ELSE 0 END)            AS total_defaults,
    ROUND(
        100.0 * SUM(CASE WHEN is_disbursed = 1 THEN default_flag ELSE 0 END)
        / NULLIF(SUM(is_disbursed), 0),
        2
    )                                                                       AS overall_default_rate_pct,
    ROUND(AVG(CASE WHEN is_disbursed = 1 THEN interest_rate END), 2)        AS avg_interest_rate_pct,
    ROUND(AVG(CASE WHEN is_disbursed = 1 THEN installment_amount END), 2)   AS avg_installment_usd
FROM loan_data;

-- 2. Loan Status Performance Breakdown (Disbursed Portfolio)
SELECT
    loan_status,
    COUNT(*)                                AS loan_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS portfolio_share_pct,
    ROUND(SUM(funded_amount), 2)            AS funded_usd,
    ROUND(SUM(total_payment), 2)            AS collected_usd,
    ROUND(SUM(outstanding_balance), 2)      AS outstanding_usd,
    ROUND(100.0 * SUM(total_payment) / NULLIF(SUM(funded_amount), 0), 2) AS collection_efficiency_pct
FROM loan_data
WHERE is_disbursed = 1
GROUP BY loan_status
ORDER BY loan_count DESC;

-- 3. Top States by Disbursed Loan Exposure (JOIN with state_region_dim + Window Share)
SELECT
    l.state,
    s.state_name,
    s.us_region,
    COUNT(*)                                AS disbursed_loans,
    ROUND(SUM(l.funded_amount), 2)          AS total_funded_usd,
    ROUND(SUM(l.outstanding_balance), 2)    AS total_outstanding_usd,
    ROUND(100.0 * SUM(l.funded_amount) / NULLIF(SUM(SUM(l.funded_amount)) OVER (), 0), 2) AS exposure_share_pct,
    ROUND(100.0 * SUM(l.default_flag) / NULLIF(COUNT(*), 0), 2) AS default_rate_pct,
    RANK() OVER (ORDER BY SUM(l.funded_amount) DESC) AS exposure_rank
FROM loan_data l
INNER JOIN state_region_dim s
    ON l.state = s.state_code
WHERE l.is_disbursed = 1
GROUP BY l.state, s.state_name, s.us_region
HAVING COUNT(*) >= 100
ORDER BY total_funded_usd DESC;

-- 4. Regional Financial Performance Rollup (PARTITION BY Window Aggregation)
SELECT DISTINCT
    s.us_region,
    COUNT(*) OVER (PARTITION BY s.us_region)                                AS region_disbursed_loans,
    ROUND(SUM(l.funded_amount) OVER (PARTITION BY s.us_region), 2)          AS region_funded_usd,
    ROUND(SUM(l.outstanding_balance) OVER (PARTITION BY s.us_region), 2)    AS region_outstanding_usd,
    ROUND(AVG(l.interest_rate) OVER (PARTITION BY s.us_region), 2)          AS region_avg_rate_pct,
    ROUND(
        100.0 * SUM(l.default_flag) OVER (PARTITION BY s.us_region)
        / NULLIF(COUNT(*) OVER (PARTITION BY s.us_region), 0),
        2
    )                                                                       AS region_default_rate_pct
FROM loan_data l
INNER JOIN state_region_dim s
    ON l.state = s.state_code
WHERE l.is_disbursed = 1
ORDER BY region_funded_usd DESC;
