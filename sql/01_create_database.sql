-- ============================================================================
-- 01_create_database.sql
-- Purpose : Initialize the MySQL 8.0 database for Loan Default Risk & Funnel
--           Analytics.
-- Target  : MySQL 8.0+
-- ============================================================================

CREATE DATABASE IF NOT EXISTS loan_risk_analytics
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE loan_risk_analytics;
