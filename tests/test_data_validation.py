"""Unit tests for synthetic data generation, cleaning pipeline, and domain invariants."""

from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from generate_dataset import generate_synthetic_dataset  # noqa: E402
from clean_data import clean_loan_dataset  # noqa: E402
from data_validation import validate_cleaned_dataframe  # noqa: E402


def test_synthetic_dataset_reproducibility_and_size() -> None:
    df1 = generate_synthetic_dataset(n_applications=10000, seed=42, inject_dirty_records=False)
    df2 = generate_synthetic_dataset(n_applications=10000, seed=42, inject_dirty_records=False)
    assert len(df1) == 10000
    pd.testing.assert_frame_equal(df1, df2)


def test_cleaning_pipeline_and_validation(tmp_path: Path) -> None:
    raw_df = generate_synthetic_dataset(n_applications=10500, seed=42, inject_dirty_records=True)
    raw_csv = tmp_path / "raw_test.csv"
    raw_df.to_csv(raw_csv, index=False)

    cleaned_df, summary = clean_loan_dataset(input_path=raw_csv)
    assert summary["duplicates_removed"] == 25
    assert summary["employment_length_imputed"] > 0
    assert len(cleaned_df) == 10500
    assert cleaned_df["employment_length"].isna().sum() == 0

    result = validate_cleaned_dataframe(cleaned_df)
    assert result.passed, f"Validation failed: {result.failures}"


def test_financial_consistency_rules() -> None:
    cleaned_path = PROJECT_ROOT / "data" / "processed" / "cleaned_loan_data.csv"
    if not cleaned_path.exists():
        return
    df = pd.read_csv(cleaned_path)
    result = validate_cleaned_dataframe(df)
    assert result.passed, f"Cleaned dataset validation failed: {result.failures}"

    # Verify realistic monotonic credit risk relationships
    grade_rates = df[df["is_disbursed"] == 1].groupby("loan_grade")["interest_rate"].mean()
    assert grade_rates["G"] > grade_rates["D"] > grade_rates["A"]

    grade_defaults = df[df["is_disbursed"] == 1].groupby("loan_grade")["default_flag"].mean()
    assert grade_defaults["G"] > grade_defaults["A"]
