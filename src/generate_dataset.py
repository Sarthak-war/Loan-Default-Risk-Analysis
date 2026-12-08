"""Dataset loader and reproducible synthetic financial data generator.

Checks ``data/raw/`` for an existing LendingClub CSV file. If none is found,
generates a reproducible synthetic loan application and repayment dataset
(default: 12,500 unique loan applications plus controlled data-quality quirks
for the cleaning pipeline) and saves it to
``data/raw/synthetic_loan_applications.csv``.

IMPORTANT: Any generated data is explicitly synthetic and must never be
presented as actual historical LendingClub results.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_SYNTHETIC_PATH = RAW_DIR / "synthetic_loan_applications.csv"
SNAPSHOT_DATE = pd.Timestamp("2026-11-30")
RANDOM_SEED = 42

US_STATES = [
    "CA", "TX", "NY", "FL", "IL", "PA", "OH", "GA", "NC", "MI",
    "NJ", "VA", "WA", "AZ", "MA", "TN", "IN", "MO", "MD", "CO",
    "WI", "MN", "SC", "AL", "LA", "KY", "OR", "OK", "CT", "NV",
]
STATE_WEIGHTS = np.array([
    0.135, 0.100, 0.082, 0.078, 0.048, 0.045, 0.040, 0.038, 0.036, 0.034,
    0.033, 0.031, 0.029, 0.028, 0.027, 0.023, 0.022, 0.021, 0.021, 0.020,
    0.018, 0.018, 0.016, 0.015, 0.014, 0.013, 0.013, 0.012, 0.011, 0.010,
])
STATE_WEIGHTS = STATE_WEIGHTS / STATE_WEIGHTS.sum()

LOAN_PURPOSES = [
    "Debt Consolidation",
    "Credit Card",
    "Home Improvement",
    "Medical",
    "Education",
    "Small Business",
]
PURPOSE_WEIGHTS = [0.46, 0.22, 0.13, 0.07, 0.06, 0.06]

HOME_OWNERSHIP_OPTS = ["MORTGAGE", "RENT", "OWN"]
VERIFICATION_OPTS = ["Verified", "Source Verified", "Not Verified"]


def find_real_lendingclub_file(raw_dir: Path = RAW_DIR) -> Path | None:
    """Return path to a real LendingClub CSV in ``raw_dir`` if present."""
    if not raw_dir.exists():
        return None
    for csv_path in sorted(raw_dir.glob("*.csv")):
        if "synthetic" not in csv_path.name.lower():
            return csv_path
    return None


def _amortized_installment(principal: np.ndarray, annual_rate_pct: np.ndarray, term_months: np.ndarray) -> np.ndarray:
    """Calculate standard monthly amortizing loan installment."""
    monthly_rate = (annual_rate_pct / 100.0) / 12.0
    factor = (1.0 + monthly_rate) ** term_months
    return principal * monthly_rate * factor / (factor - 1.0)


def _remaining_principal(
    principal: float, annual_rate_pct: float, term_months: int, payments_made: int
) -> float:
    """Calculate remaining principal balance after ``payments_made`` installments."""
    if payments_made <= 0:
        return float(principal)
    if payments_made >= term_months:
        return 0.0
    r = (annual_rate_pct / 100.0) / 12.0
    factor_n = (1.0 + r) ** term_months
    factor_k = (1.0 + r) ** payments_made
    return float(principal * (factor_n - factor_k) / (factor_n - 1.0))


def generate_synthetic_dataset(
    n_applications: int = 12500,
    seed: int = RANDOM_SEED,
    inject_dirty_records: bool = True,
) -> pd.DataFrame:
    """Generate a realistic synthetic consumer loan dataset.

    Parameters
    ----------
    n_applications : int
        Number of unique loan applications to generate (must be >= 10,000).
    seed : int
        Fixed random seed for full reproducibility.
    inject_dirty_records : bool
        Whether to include minor realistic data quality issues (duplicate
        rows, missing employment lengths, whitespace) for cleaning pipelines.

    Returns
    -------
    pd.DataFrame
        Generated dataset with all required borrower, funnel, and repayment columns.
    """
    if n_applications < 10000:
        raise ValueError("n_applications must be at least 10,000.")

    rng = np.random.default_rng(seed)

    # 1. Identifiers and application dates (24 monthly cohorts: 2024-01 to 2025-12)
    loan_ids = np.arange(1000001, 1000001 + n_applications, dtype=np.int64)
    # ~6% repeat borrowers share member_ids
    unique_members = int(n_applications * 0.94)
    base_member_ids = np.arange(5000001, 5000001 + unique_members, dtype=np.int64)
    extra_members = rng.choice(base_member_ids, size=n_applications - unique_members, replace=True)
    member_ids = np.concatenate([base_member_ids, extra_members])
    rng.shuffle(member_ids)

    start_ts = pd.Timestamp("2024-01-01")
    end_ts = pd.Timestamp("2025-12-31")
    total_days = (end_ts - start_ts).days + 1
    # Slight seasonal growth in application volume over time
    day_offsets = rng.integers(0, total_days, size=n_applications)
    app_dates = pd.to_datetime(start_ts) + pd.to_timedelta(day_offsets, unit="D")

    # 2. Borrower financials & demographics
    annual_income = np.exp(rng.normal(loc=np.log(62000), scale=0.52, size=n_applications))
    annual_income = np.round(np.clip(annual_income, 15000.0, 200000.0), 2)

    employment_length = rng.integers(0, 21, size=n_applications)

    # Credit score positively correlated with log(income) and employment stability
    income_z = (np.log(annual_income) - np.log(62000)) / 0.52
    emp_z = (employment_length - 10.0) / 6.0
    credit_score_raw = 690.0 + 26.0 * income_z + 8.0 * emp_z + rng.normal(0.0, 48.0, size=n_applications)
    credit_score = np.round(np.clip(credit_score_raw, 550, 850)).astype(int)

    # Debt-to-income negatively correlated with credit score & income
    score_z = (credit_score - 690.0) / 52.0
    dti_raw = 0.24 - 0.055 * score_z - 0.02 * income_z + rng.normal(0.0, 0.085, size=n_applications)
    debt_to_income = np.round(np.clip(dti_raw, 0.05, 0.60), 4)

    # Home ownership probabilities depend on income
    home_ownership = np.empty(n_applications, dtype=object)
    for i in range(n_applications):
        if annual_income[i] >= 80000:
            probs = [0.60, 0.25, 0.15]
        elif annual_income[i] >= 45000:
            probs = [0.46, 0.42, 0.12]
        else:
            probs = [0.24, 0.64, 0.12]
        home_ownership[i] = rng.choice(HOME_OWNERSHIP_OPTS, p=probs)

    states = rng.choice(US_STATES, size=n_applications, p=STATE_WEIGHTS)
    loan_purpose = rng.choice(LOAN_PURPOSES, size=n_applications, p=PURPOSE_WEIGHTS)
    verification_status = rng.choice(VERIFICATION_OPTS, size=n_applications, p=[0.36, 0.34, 0.30])

    # 3. Loan terms & requested amount
    loan_amount_raw = 6500.0 + 0.19 * annual_income + rng.normal(0.0, 6500.0, size=n_applications)
    loan_amount = np.round(np.clip(loan_amount_raw, 5000.0, 50000.0) / 250.0) * 250.0

    # Larger loans more likely to choose 60 months
    p_60m = np.clip(0.15 + 0.32 * (loan_amount - 5000.0) / 45000.0, 0.12, 0.55)
    term_months = np.where(rng.random(n_applications) < p_60m, 60, 36)

    # 4. Loan grade (A-G) driven by credit score, DTI, and term
    risk_index = (
        -1.35 * ((credit_score - 690.0) / 50.0)
        + 0.70 * ((debt_to_income - 0.24) / 0.10)
        + 0.25 * (term_months == 60).astype(float)
        + rng.normal(0.0, 0.45, size=n_applications)
    )
    grade_bins = [-np.inf, -1.10, -0.30, 0.55, 1.35, 2.05, 2.70, np.inf]
    grade_labels = ["A", "B", "C", "D", "E", "F", "G"]
    loan_grade = pd.cut(risk_index, bins=grade_bins, labels=grade_labels).astype(str)

    grade_base_rate = {
        "A": 7.4, "B": 10.9, "C": 14.6, "D": 18.4, "E": 22.2, "F": 25.8, "G": 28.4
    }
    base_rates = np.array([grade_base_rate[g] for g in loan_grade])
    term_adj = np.where(term_months == 60, 0.85, 0.0)
    interest_rate = np.round(
        np.clip(base_rates + term_adj + rng.normal(0.0, 0.95, size=n_applications), 5.0, 30.0),
        2,
    )

    # 5. Funnel decisions: Application -> Approval -> Disbursement
    approval_logit = (
        2.15
        + 1.35 * ((credit_score - 640.0) / 50.0)
        - 1.15 * ((debt_to_income - 0.35) / 0.12)
        + 0.35 * ((annual_income - 45000.0) / 30000.0)
    )
    p_approve = 1.0 / (1.0 + np.exp(-approval_logit))
    is_approved = rng.random(n_applications) < p_approve

    # Approved -> Disbursed (higher interest rate causes slight borrower withdrawal)
    disb_logit = 3.45 - 0.06 * (interest_rate - 14.0)
    p_disburse = 1.0 / (1.0 + np.exp(-disb_logit))
    is_disbursed = is_approved & (rng.random(n_applications) < p_disburse)

    approval_dates = np.full(n_applications, np.datetime64("NaT"), dtype="datetime64[ns]")
    disbursement_dates = np.full(n_applications, np.datetime64("NaT"), dtype="datetime64[ns]")
    first_payment_dates = np.full(n_applications, np.datetime64("NaT"), dtype="datetime64[ns]")
    last_payment_dates = np.full(n_applications, np.datetime64("NaT"), dtype="datetime64[ns]")

    approval_lags = rng.integers(1, 8, size=n_applications)
    disb_lags = rng.integers(1, 10, size=n_applications)

    app_dates_np = app_dates.to_numpy(dtype="datetime64[ns]")
    approval_dates[is_approved] = app_dates_np[is_approved] + approval_lags[is_approved].astype("timedelta64[D]")
    disbursement_dates[is_disbursed] = approval_dates[is_disbursed] + disb_lags[is_disbursed].astype("timedelta64[D]")
    first_payment_dates[is_disbursed] = disbursement_dates[is_disbursed] + np.timedelta64(30, "D")

    # Funded amount: <= loan_amount (0 if not disbursed)
    partial_mask = rng.random(n_applications) < 0.08
    partial_ratio = rng.uniform(0.85, 0.99, size=n_applications)
    funded_amount = np.where(
        is_disbursed,
        np.where(partial_mask, np.round(loan_amount * partial_ratio / 50.0) * 50.0, loan_amount),
        0.0,
    )
    funded_amount = np.minimum(funded_amount, loan_amount)

    # Scheduled installment for disbursed loans
    scheduled_installment = _amortized_installment(
        np.maximum(funded_amount, 1.0), interest_rate, term_months
    )
    installment_amount = np.where(is_disbursed, np.round(scheduled_installment, 2), 0.0)

    # 6. Repayment & Default simulation for disbursed loans
    loan_status = np.full(n_applications, None, dtype=object)
    total_payment = np.zeros(n_applications, dtype=float)
    outstanding_balance = np.zeros(n_applications, dtype=float)
    default_flag = np.zeros(n_applications, dtype=int)

    grade_default_logit_offset = {
        "A": -1.45, "B": -0.75, "C": -0.15, "D": 0.35, "E": 0.80, "F": 1.20, "G": 1.55
    }
    purpose_logit_offset = {
        "Debt Consolidation": 0.05,
        "Credit Card": -0.15,
        "Home Improvement": -0.20,
        "Medical": 0.20,
        "Education": 0.00,
        "Small Business": 0.38,
    }

    for i in range(n_applications):
        if not is_disbursed[i]:
            continue

        disb_ts = pd.Timestamp(disbursement_dates[i])
        first_pay_ts = pd.Timestamp(first_payment_dates[i])
        months_elapsed = max(
            1,
            (SNAPSHOT_DATE.year - disb_ts.year) * 12 + (SNAPSHOT_DATE.month - disb_ts.month),
        )
        term = int(term_months[i])
        rate = float(interest_rate[i])
        prin = float(funded_amount[i])
        inst = float(installment_amount[i])

        # Underlying lifetime default probability
        inc_term = -0.32 * ((annual_income[i] - 60000.0) / 35000.0)
        cs_term = -0.55 * ((credit_score[i] - 690.0) / 55.0)
        dti_term = 0.45 * ((debt_to_income[i] - 0.25) / 0.12)
        ten_term = 0.28 if term == 60 else 0.0
        def_logit = (
            -1.95
            + grade_default_logit_offset[loan_grade[i]]
            + purpose_logit_offset[loan_purpose[i]]
            + inc_term
            + cs_term
            + dti_term
            + ten_term
        )
        p_def_lifetime = 1.0 / (1.0 + np.exp(-def_logit))
        # Scale by loan seasoning (newer cohorts have had less time to default)
        seasoning_factor = min(1.0, (months_elapsed / 24.0) ** 0.75)
        p_def_observed = p_def_lifetime * seasoning_factor

        if rng.random() < p_def_observed:
            # Charged Off (Default)
            max_k = min(months_elapsed, term - 1)
            if max_k <= 2:
                k = max(1, max_k)
            else:
                k = int(rng.integers(2, max_k + 1))
            rem_prin = _remaining_principal(prin, rate, term, k)
            recovery = rem_prin * float(rng.uniform(0.05, 0.22))
            paid = round(k * inst + recovery, 2)
            out_bal = round(max(rem_prin - recovery, 100.0), 2)

            loan_status[i] = "Charged Off"
            default_flag[i] = 1
            total_payment[i] = paid
            outstanding_balance[i] = out_bal
            last_pay_ts = min(SNAPSHOT_DATE, first_pay_ts + pd.DateOffset(months=k - 1))
            last_payment_dates[i] = last_pay_ts.to_datetime64()
        else:
            # Non-defaulted disbursed loan
            matured = months_elapsed >= term
            early_payoff = (months_elapsed >= 12) and (rng.random() < 0.28)
            if matured or early_payoff:
                if matured:
                    k = term
                    paid = round(term * inst, 2)
                else:
                    k = int(rng.integers(10, min(months_elapsed, term) + 1))
                    rem_prin = _remaining_principal(prin, rate, term, k)
                    paid = round(k * inst + rem_prin, 2)
                loan_status[i] = "Fully Paid"
                default_flag[i] = 0
                total_payment[i] = paid
                outstanding_balance[i] = 0.0
                last_pay_ts = min(SNAPSHOT_DATE, first_pay_ts + pd.DateOffset(months=max(0, k - 1)))
                last_payment_dates[i] = last_pay_ts.to_datetime64()
            else:
                # Active loan: Current or Late (NOT automatically classified as default)
                is_late = rng.random() < (0.04 + 0.07 * (loan_grade[i] in {"E", "F", "G"}))
                if is_late:
                    missed = int(rng.integers(1, 4))
                    k = max(1, months_elapsed - missed)
                    loan_status[i] = "Late"
                else:
                    k = min(months_elapsed, term - 1)
                    loan_status[i] = "Current"

                rem_prin = _remaining_principal(prin, rate, term, k)
                paid = round(k * inst, 2)
                default_flag[i] = 0
                total_payment[i] = paid
                outstanding_balance[i] = round(max(rem_prin, 50.0), 2)
                last_pay_ts = min(SNAPSHOT_DATE, first_pay_ts + pd.DateOffset(months=max(0, k - 1)))
                last_payment_dates[i] = last_pay_ts.to_datetime64()

    df = pd.DataFrame(
        {
            "loan_id": loan_ids,
            "member_id": member_ids,
            "loan_amount": np.round(loan_amount, 2),
            "funded_amount": np.round(funded_amount, 2),
            "annual_income": annual_income,
            "employment_length": employment_length.astype(float),
            "home_ownership": home_ownership,
            "loan_grade": loan_grade,
            "loan_purpose": loan_purpose,
            "interest_rate": interest_rate,
            "term_months": term_months,
            "debt_to_income": debt_to_income,
            "credit_score": credit_score,
            "application_date": pd.to_datetime(app_dates).strftime("%Y-%m-%d"),
            "approval_date": pd.to_datetime(approval_dates).strftime("%Y-%m-%d"),
            "disbursement_date": pd.to_datetime(disbursement_dates).strftime("%Y-%m-%d"),
            "first_payment_date": pd.to_datetime(first_payment_dates).strftime("%Y-%m-%d"),
            "last_payment_date": pd.to_datetime(last_payment_dates).strftime("%Y-%m-%d"),
            "loan_status": loan_status,
            "total_payment": np.round(total_payment, 2),
            "outstanding_balance": np.round(outstanding_balance, 2),
            "default_flag": default_flag,
            "state": states,
            "verification_status": verification_status,
            "installment_amount": installment_amount,
        }
    )

    # Ensure date NaT strings become clean NaNs in CSV
    for col in ["approval_date", "disbursement_date", "first_payment_date", "last_payment_date"]:
        df[col] = df[col].replace("NaT", np.nan)

    if inject_dirty_records:
        # 1) Inject ~1.2% missing employment_length values
        miss_idx = rng.choice(df.index, size=int(0.012 * len(df)), replace=False)
        df.loc[miss_idx, "employment_length"] = np.nan

        # 2) Inject minor whitespace / casing quirks on ~1% of verification_status
        ws_idx = rng.choice(df.index, size=int(0.01 * len(df)), replace=False)
        df.loc[ws_idx, "verification_status"] = " " + df.loc[ws_idx, "verification_status"] + " "

        # 3) Append 25 exact duplicate rows to test deduplication
        dup_rows = df.sample(n=25, random_state=seed)
        df = pd.concat([df, dup_rows], ignore_index=True)

    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Load real LendingClub CSV or generate synthetic loan dataset.")
    parser.add_argument("--rows", type=int, default=12500, help="Unique loan applications to generate (>=10000).")
    parser.add_argument("--seed", type=int, default=RANDOM_SEED, help="Random seed.")
    parser.add_argument("--output", type=Path, default=DEFAULT_SYNTHETIC_PATH, help="Output CSV path.")
    args = parser.parse_args()

    real_file = find_real_lendingclub_file()
    if real_file is not None:
        print(f"[INFO] Real LendingClub dataset detected at: {real_file}")
        print("[INFO] Skipping synthetic generation. Run clean_data.py against this file.")
        return

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print("[NOTICE] Real LendingClub dataset not found in data/raw/.")
    print(f"[SYNTHETIC DATA] Generating {args.rows:,} reproducible synthetic loan applications (seed={args.seed})...")
    df = generate_synthetic_dataset(n_applications=args.rows, seed=args.seed, inject_dirty_records=True)
    df.to_csv(args.output, index=False)

    disbursed = df.drop_duplicates(subset=["loan_id"])["disbursement_date"].notna().sum()
    defaults = df.drop_duplicates(subset=["loan_id"])["default_flag"].sum()
    print(f"[SUCCESS] Saved {len(df):,} raw rows ({df['loan_id'].nunique():,} unique applications) to {args.output}")
    print(f"[SUMMARY] Disbursed loans: {disbursed:,} | Charged Off defaults: {defaults:,}")


if __name__ == "__main__":
    main()
