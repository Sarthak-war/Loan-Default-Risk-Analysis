"""Data validation module enforcing financial domain and schema invariants."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = [
    "loan_id",
    "member_id",
    "loan_amount",
    "funded_amount",
    "annual_income",
    "employment_length",
    "home_ownership",
    "loan_grade",
    "loan_purpose",
    "interest_rate",
    "term_months",
    "debt_to_income",
    "credit_score",
    "application_date",
    "approval_date",
    "disbursement_date",
    "first_payment_date",
    "last_payment_date",
    "loan_status",
    "total_payment",
    "outstanding_balance",
    "default_flag",
    "state",
    "verification_status",
    "installment_amount",
    "income_band",
    "credit_score_band",
    "loan_amount_band",
    "loan_duration_category",
    "loan_month",
    "disbursement_month",
    "borrower_risk_category",
]

ALLOWED_LOAN_GRADES = {"A", "B", "C", "D", "E", "F", "G"}
ALLOWED_DISBURSED_STATUSES = {"Fully Paid", "Current", "Late", "Charged Off"}
ALLOWED_RISK_CATEGORIES = {"Low Risk", "Medium Risk", "High Risk"}


@dataclass
class ValidationResult:
    """Outcome of running all data quality checks."""

    passed: bool
    checks_run: int
    failures: list[str]


def validate_cleaned_dataframe(df: pd.DataFrame) -> ValidationResult:
    """Validate schema, ranges, funnel integrity, and financial consistency."""
    failures: list[str] = []
    checks = 0

    # 1. Required columns
    checks += 1
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        failures.append(f"Missing required columns: {missing_cols}")

    # 2. Minimum record count (>= 10,000)
    checks += 1
    if len(df) < 10000:
        failures.append(f"Expected >= 10,000 records, found {len(df)}")

    # 3. Unique loan_id
    checks += 1
    if df["loan_id"].duplicated().any():
        failures.append("Duplicate loan_id values detected.")

    # 4. Financial bounds
    checks += 1
    if not ((df["loan_amount"] >= 5000) & (df["loan_amount"] <= 50000)).all():
        failures.append("loan_amount out of [5000, 50000] bounds.")

    checks += 1
    if not ((df["annual_income"] >= 15000) & (df["annual_income"] <= 200000)).all():
        failures.append("annual_income out of [15000, 200000] bounds.")

    checks += 1
    if not ((df["interest_rate"] >= 5.0) & (df["interest_rate"] <= 30.0)).all():
        failures.append("interest_rate out of [5.0, 30.0] bounds.")

    checks += 1
    if not ((df["credit_score"] >= 550) & (df["credit_score"] <= 850)).all():
        failures.append("credit_score out of [550, 850] bounds.")

    checks += 1
    if not ((df["debt_to_income"] >= 0.05) & (df["debt_to_income"] <= 0.60)).all():
        failures.append("debt_to_income out of [0.05, 0.60] bounds.")

    checks += 1
    if not df["term_months"].isin([36, 60]).all():
        failures.append("term_months contains values other than 36 or 60.")

    # 5. Categorical domain checks
    checks += 1
    if not df["loan_grade"].isin(ALLOWED_LOAN_GRADES).all():
        failures.append("Invalid loan_grade values found.")

    checks += 1
    disbursed = df[df["disbursement_date"].notna()]
    if not disbursed["loan_status"].isin(ALLOWED_DISBURSED_STATUSES).all():
        failures.append("Disbursed loans contain invalid loan_status values.")

    checks += 1
    if not df["borrower_risk_category"].isin(ALLOWED_RISK_CATEGORIES).all():
        failures.append("Invalid borrower_risk_category values found.")

    # 6. Funnel & disbursement consistency
    checks += 1
    if (df["funded_amount"] > df["loan_amount"]).any():
        failures.append("funded_amount exceeds loan_amount.")

    checks += 1
    if (df["disbursement_date"].notna() & df["approval_date"].isna()).any():
        failures.append("Loans disbursed without an approval_date.")

    # 7. Repayment & default consistency
    checks += 1
    fully_paid = df[df["loan_status"] == "Fully Paid"]
    if (fully_paid["outstanding_balance"] != 0).any():
        failures.append("Fully Paid loans have non-zero outstanding_balance.")

    checks += 1
    charged_off = df[df["loan_status"] == "Charged Off"]
    if (charged_off["default_flag"] != 1).any():
        failures.append("Charged Off loans must have default_flag == 1.")

    checks += 1
    non_charged = df[df["loan_status"].isin(["Current", "Late", "Fully Paid"])]
    if (non_charged["default_flag"] != 0).any():
        failures.append("Current, Late, or Fully Paid loans must not have default_flag == 1.")

    # 8. Monotonic relationship sanity: Grade G mean interest rate > Grade A mean interest rate
    checks += 1
    grade_rates = df.groupby("loan_grade")["interest_rate"].mean()
    if "A" in grade_rates and "G" in grade_rates and grade_rates["G"] <= grade_rates["A"]:
        failures.append("Expected Grade G average interest rate > Grade A average interest rate.")

    return ValidationResult(passed=len(failures) == 0, checks_run=checks, failures=failures)


def main() -> None:
    cleaned_path = Path(__file__).resolve().parent.parent / "data" / "processed" / "cleaned_loan_data.csv"
    df = pd.read_csv(cleaned_path)
    result = validate_cleaned_dataframe(df)
    print(f"[VALIDATION] Checks run: {result.checks_run} | Passed: {result.passed}")
    if not result.passed:
        for err in result.failures:
            print(f"  [FAIL] {err}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
