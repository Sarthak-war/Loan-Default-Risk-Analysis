"""Unit tests for KPI formulas, funnel conversion rates, cohort outputs, and SQL syntax."""

from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd
import sqlglot

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from analysis import (  # noqa: E402
    compute_cohort_matrix,
    compute_funnel_table,
    compute_portfolio_kpis,
)


def _sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "loan_id": 1,
                "loan_amount": 10000.0,
                "funded_amount": 10000.0,
                "total_payment": 11200.0,
                "outstanding_balance": 0.0,
                "default_flag": 0,
                "interest_rate": 10.0,
                "installment_amount": 322.67,
                "loan_status": "Fully Paid",
                "is_approved": 1,
                "is_disbursed": 1,
                "disbursement_date": "2024-01-15",
                "last_payment_date": "2026-06-15",
            },
            {
                "loan_id": 2,
                "loan_amount": 20000.0,
                "funded_amount": 20000.0,
                "total_payment": 5000.0,
                "outstanding_balance": 16000.0,
                "default_flag": 1,
                "interest_rate": 20.0,
                "installment_amount": 750.0,
                "loan_status": "Charged Off",
                "is_approved": 1,
                "is_disbursed": 1,
                "disbursement_date": "2024-03-10",
                "last_payment_date": "2024-10-10",
            },
            {
                "loan_id": 3,
                "loan_amount": 15000.0,
                "funded_amount": 0.0,
                "total_payment": 0.0,
                "outstanding_balance": 0.0,
                "default_flag": 0,
                "interest_rate": 14.0,
                "installment_amount": 0.0,
                "loan_status": None,
                "is_approved": 1,
                "is_disbursed": 0,
                "disbursement_date": None,
                "last_payment_date": None,
            },
            {
                "loan_id": 4,
                "loan_amount": 12000.0,
                "funded_amount": 0.0,
                "total_payment": 0.0,
                "outstanding_balance": 0.0,
                "default_flag": 0,
                "interest_rate": 18.0,
                "installment_amount": 0.0,
                "loan_status": None,
                "is_approved": 0,
                "is_disbursed": 0,
                "disbursement_date": None,
                "last_payment_date": None,
            },
        ]
    )


def test_portfolio_kpis_math() -> None:
    df = _sample_df()
    kpis = compute_portfolio_kpis(df)
    assert kpis["total_applications"] == 4
    assert kpis["approved_loans"] == 3
    assert kpis["disbursed_loans"] == 2
    assert kpis["approval_conversion_rate"] == 0.75
    assert round(kpis["approval_to_disbursement_rate"], 4) == round(2 / 3, 4)
    assert kpis["overall_funnel_conversion_rate"] == 0.50
    assert kpis["total_funded_amount"] == 30000.0
    assert kpis["total_collected_amount"] == 16200.0
    assert kpis["total_outstanding_balance"] == 16000.0
    assert kpis["collection_efficiency"] == round(16200.0 / 30000.0, 4)
    assert kpis["default_rate"] == 0.50


def test_funnel_table_consistency() -> None:
    df = _sample_df()
    funnel = compute_funnel_table(df)
    assert list(funnel["loan_count"]) == [4, 3, 2]
    assert list(funnel["drop_off_count"]) == [0, 1, 1]


def test_cohort_matrix_generation() -> None:
    df = _sample_df()
    disbursed = df[df["is_disbursed"] == 1].copy()
    summary, heatmap = compute_cohort_matrix(disbursed)
    assert len(summary) == 2
    assert list(heatmap.columns) == ["M3", "M6", "M12", "M18", "M24"]


def test_sql_scripts_parse_valid_mysql() -> None:
    sql_dir = PROJECT_ROOT / "sql"
    sql_files = sorted(sql_dir.glob("*.sql"))
    assert len(sql_files) == 8
    for sql_file in sql_files:
        text = sql_file.read_text(encoding="utf-8")
        # 03_data_import.sql uses MySQL-specific LOAD DATA LOCAL INFILE which sqlglot may skip
        if sql_file.name == "03_data_import.sql":
            assert "LOAD DATA LOCAL INFILE" in text
            continue
        parsed = sqlglot.parse(text, read="mysql")
        assert len(parsed) > 0, f"No SQL statements parsed in {sql_file.name}"
