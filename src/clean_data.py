"""Data cleaning and feature engineering pipeline for Loan Default Risk Analysis.

Loads raw loan application data (real LendingClub CSV if available, otherwise
the reproducible synthetic dataset), performs inspection, deduplication,
type coercion, structural vs. non-structural missing value handling, outlier
detection, financial consistency checks, and derived feature creation.

Outputs:
    - ``data/processed/cleaned_loan_data.csv``
    - ``data/processed/tableau_loan_data.csv``
    - ``data/processed/cleaning_summary.json``
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "synthetic_loan_applications.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CLEANED_PATH = PROCESSED_DIR / "cleaned_loan_data.csv"
TABLEAU_PATH = PROCESSED_DIR / "tableau_loan_data.csv"
SUMMARY_PATH = PROCESSED_DIR / "cleaning_summary.json"

DATE_COLUMNS = [
    "application_date",
    "approval_date",
    "disbursement_date",
    "first_payment_date",
    "last_payment_date",
]

NUMERIC_COLUMNS = [
    "loan_id",
    "member_id",
    "loan_amount",
    "funded_amount",
    "annual_income",
    "employment_length",
    "interest_rate",
    "term_months",
    "debt_to_income",
    "credit_score",
    "total_payment",
    "outstanding_balance",
    "default_flag",
    "installment_amount",
]


def assign_income_band(income: pd.Series) -> pd.Series:
    """Categorize annual income into four interpretable borrower brackets."""
    bins = [-np.inf, 40000, 65000, 100000, np.inf]
    labels = ["Low (<$40K)", "Lower-Middle ($40K-$65K)", "Upper-Middle ($65K-$100K)", "High ($100K+)"]
    return pd.cut(income, bins=bins, labels=labels, right=False).astype(str)


def assign_credit_score_band(score: pd.Series) -> pd.Series:
    """Categorize FICO-style credit scores into standard credit tiers."""
    bins = [-np.inf, 620, 670, 740, 800, np.inf]
    labels = ["Poor (<620)", "Fair (620-669)", "Good (670-739)", "Very Good (740-799)", "Excellent (800+)"]
    return pd.cut(score, bins=bins, labels=labels, right=False).astype(str)


def assign_loan_amount_band(amount: pd.Series) -> pd.Series:
    """Categorize requested loan amount into portfolio size tiers."""
    bins = [-np.inf, 12000, 25000, 35000, np.inf]
    labels = ["Small ($5K-$12K)", "Medium ($12K-$25K)", "Large ($25K-$35K)", "Jumbo ($35K-$50K)"]
    return pd.cut(amount, bins=bins, labels=labels, right=False).astype(str)


def assign_borrower_risk_category(df: pd.DataFrame) -> pd.Series:
    """Segment borrowers into Low, Medium, or High Risk using transparent rules.

    Note: This is an analytical underwriting segmentation heuristic based on
    application-time features (credit score, DTI, loan grade, tenure) and is
    NOT a production credit-scoring model.
    """
    points = np.zeros(len(df), dtype=int)

    points += np.where(df["credit_score"] < 640, 3,
              np.where(df["credit_score"] < 700, 2,
              np.where(df["credit_score"] < 750, 1, 0)))

    points += np.where(df["debt_to_income"] >= 0.35, 2,
              np.where(df["debt_to_income"] >= 0.22, 1, 0))

    points += np.where(df["loan_grade"].isin(["E", "F", "G"]), 2,
              np.where(df["loan_grade"].isin(["C", "D"]), 1, 0))

    points += np.where(df["term_months"] == 60, 1, 0)

    return pd.Series(
        np.where(points >= 5, "High Risk", np.where(points >= 3, "Medium Risk", "Low Risk")),
        index=df.index,
    )


def detect_iqr_outliers(df: pd.DataFrame, columns: list[str]) -> dict[str, dict[str, float]]:
    """Identify numeric outliers using the 1.5*IQR rule without deleting records."""
    outlier_report: dict[str, dict[str, float]] = {}
    for col in columns:
        series = df[col].dropna()
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        count = int(((series < lower) | (series > upper)).sum())
        outlier_report[col] = {
            "q1": round(q1, 4),
            "q3": round(q3, 4),
            "iqr": round(iqr, 4),
            "lower_bound": round(lower, 4),
            "upper_bound": round(upper, 4),
            "outlier_count": count,
            "outlier_pct": round(100.0 * count / max(len(series), 1), 2),
        }
    return outlier_report


def clean_loan_dataset(input_path: Path = RAW_PATH) -> tuple[pd.DataFrame, dict]:
    """Run the end-to-end cleaning and feature engineering pipeline."""
    if not input_path.exists():
        raise FileNotFoundError(f"Raw dataset not found at {input_path}. Run generate_dataset.py first.")

    df = pd.read_csv(input_path)
    raw_rows, raw_cols = df.shape

    # 1. Standardize string columns (strip accidental whitespace)
    str_cols = df.select_dtypes(include=["object", "string"]).columns.tolist()
    for col in str_cols:
        if col not in DATE_COLUMNS:
            df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)

    # 2. Missing value audit prior to cleaning
    missing_before = df.isna().sum().to_dict()

    # 3. Remove duplicate loan_ids (keep first occurrence)
    dup_count = int(df.duplicated(subset=["loan_id"]).sum())
    df = df.drop_duplicates(subset=["loan_id"], keep="first").reset_index(drop=True)

    # 4. Coerce numeric types safely
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["loan_id"] = df["loan_id"].astype("int64")
    df["member_id"] = df["member_id"].astype("int64")
    df["term_months"] = df["term_months"].astype("int64")
    df["credit_score"] = df["credit_score"].astype("int64")

    # 5. Parse dates into datetime64[ns]
    for col in DATE_COLUMNS:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # 6. Handle missing values appropriately without dropping valid applications
    # Impute missing employment_length with median employment length by loan_grade
    emp_missing_count = int(df["employment_length"].isna().sum())
    if emp_missing_count > 0:
        grade_medians = df.groupby("loan_grade")["employment_length"].transform("median")
        df["employment_length"] = df["employment_length"].fillna(grade_medians).fillna(df["employment_length"].median())
    df["employment_length"] = df["employment_length"].round().astype("int64")

    # Structural nulls: approval_date, disbursement_date, first_payment_date, last_payment_date, loan_status
    # remain NULL/NaN when an application was rejected or approved-but-not-disbursed.

    # 7. Enforce financial business rules & consistency
    df["funded_amount"] = np.minimum(df["funded_amount"].fillna(0.0), df["loan_amount"])
    df.loc[df["disbursement_date"].isna(), "funded_amount"] = 0.0
    df.loc[df["disbursement_date"].isna(), "total_payment"] = 0.0
    df.loc[df["disbursement_date"].isna(), "outstanding_balance"] = 0.0
    df.loc[df["disbursement_date"].isna(), "installment_amount"] = 0.0

    # Ensure default_flag strictly reflects Charged Off loans
    df["default_flag"] = np.where(df["loan_status"] == "Charged Off", 1, 0).astype("int64")
    # Ensure Fully Paid loans have zero outstanding balance
    df.loc[df["loan_status"] == "Fully Paid", "outstanding_balance"] = 0.0

    # 8. Outlier inspection (retained as legitimate tail observations)
    outlier_summary = detect_iqr_outliers(
        df, ["annual_income", "loan_amount", "debt_to_income", "interest_rate"]
    )

    # 9. Derived features
    df["is_approved"] = df["approval_date"].notna().astype("int64")
    df["is_disbursed"] = (df["disbursement_date"].notna() & (df["funded_amount"] > 0)).astype("int64")
    df["funnel_stage"] = np.where(
        df["is_disbursed"] == 1,
        "Disbursed",
        np.where(df["is_approved"] == 1, "Approved - Not Disbursed", "Not Approved"),
    )

    df["income_band"] = assign_income_band(df["annual_income"])
    df["credit_score_band"] = assign_credit_score_band(df["credit_score"])
    df["loan_amount_band"] = assign_loan_amount_band(df["loan_amount"])
    df["loan_duration_category"] = np.where(
        df["term_months"] == 36, "Short-Term (36 Months)", "Long-Term (60 Months)"
    )
    df["loan_month"] = df["application_date"].dt.to_period("M").astype(str)
    df["disbursement_month"] = df["disbursement_date"].dt.to_period("M").astype(str)
    df.loc[df["disbursement_date"].isna(), "disbursement_month"] = np.nan
    df["borrower_risk_category"] = assign_borrower_risk_category(df)

    # Additional analytical helper metrics
    df["collection_ratio"] = np.where(
        df["funded_amount"] > 0,
        np.round(df["total_payment"] / df["funded_amount"], 4),
        0.0,
    )

    summary = {
        "source_file": str(input_path),
        "raw_shape": [int(raw_rows), int(raw_cols)],
        "cleaned_shape": [int(df.shape[0]), int(df.shape[1])],
        "duplicates_removed": dup_count,
        "employment_length_imputed": emp_missing_count,
        "missing_before_cleaning": {k: int(v) for k, v in missing_before.items()},
        "missing_after_cleaning": {k: int(v) for k, v in df.isna().sum().to_dict().items()},
        "outliers_detected_retained": outlier_summary,
        "funnel_counts": {
            "total_applications": int(len(df)),
            "approved_loans": int(df["is_approved"].sum()),
            "disbursed_loans": int(df["is_disbursed"].sum()),
        },
    }

    return df, summary


def save_outputs(df: pd.DataFrame, summary: dict) -> None:
    """Persist cleaned dataset, Tableau-ready CSV, and JSON audit summary."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    df_out = df.copy()
    for col in DATE_COLUMNS:
        df_out[col] = df_out[col].dt.strftime("%Y-%m-%d")

    df_out.to_csv(CLEANED_PATH, index=False)

    # Tableau-ready CSV uses explicit 'Not Disbursed' label for un-disbursed loan_status
    # so Tableau filters never display ambiguous '(Null)' labels.
    df_tab = df_out.copy()
    df_tab["loan_status_tableau"] = df_tab["loan_status"].fillna(df_tab["funnel_stage"])
    df_tab.to_csv(TABLEAU_PATH, index=False)

    with open(SUMMARY_PATH, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)


def main() -> None:
    df, summary = clean_loan_dataset()
    save_outputs(df, summary)
    print(f"[CLEANING COMPLETE] Raw: {summary['raw_shape']} -> Cleaned: {summary['cleaned_shape']}")
    print(f"  - Duplicates removed: {summary['duplicates_removed']}")
    print(f"  - Employment length imputed: {summary['employment_length_imputed']}")
    print(f"  - Saved cleaned CSV: {CLEANED_PATH}")
    print(f"  - Saved Tableau CSV: {TABLEAU_PATH}")


if __name__ == "__main__":
    main()
