"""Core financial risk, funnel, KPI, cohort analysis, and visualization module.

Computes portfolio KPIs, funnel conversion metrics, default risk breakdowns,
monthly disbursement trends, and cohort repayment matrices from the cleaned
dataset, and generates publication-ready Matplotlib/Seaborn figures.
"""

from __future__ import annotations

import json
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_loan_data.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"

INCOME_ORDER = [
    "Low (<$40K)",
    "Lower-Middle ($40K-$65K)",
    "Upper-Middle ($65K-$100K)",
    "High ($100K+)",
]
CREDIT_ORDER = [
    "Poor (<620)",
    "Fair (620-669)",
    "Good (670-739)",
    "Very Good (740-799)",
    "Excellent (800+)",
]
GRADE_ORDER = ["A", "B", "C", "D", "E", "F", "G"]
RISK_ORDER = ["Low Risk", "Medium Risk", "High Risk"]

# Banking-inspired palette
NAVY = "#1B365D"
SLATE_BLUE = "#336699"
TEAL = "#2A9D8F"
AMBER = "#E9C46A"
CORAL = "#E76F51"
CRIMSON = "#B22222"


def compute_portfolio_kpis(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute core lending, funnel, and financial performance KPIs."""
    total_apps = int(len(df))
    approved_df = df[df["is_approved"] == 1]
    disbursed_df = df[df["is_disbursed"] == 1]

    approved_count = int(len(approved_df))
    disbursed_count = int(len(disbursed_df))

    total_requested = float(df["loan_amount"].sum())
    total_funded = float(disbursed_df["funded_amount"].sum())
    total_collected = float(disbursed_df["total_payment"].sum())
    total_outstanding = float(disbursed_df["outstanding_balance"].sum())
    default_count = int(disbursed_df["default_flag"].sum())

    approval_conv = (approved_count / total_apps) if total_apps else 0.0
    disb_conv = (disbursed_count / approved_count) if approved_count else 0.0
    overall_conv = (disbursed_count / total_apps) if total_apps else 0.0
    default_rate = (default_count / disbursed_count) if disbursed_count else 0.0
    collection_eff = (total_collected / total_funded) if total_funded else 0.0

    return {
        "total_applications": total_apps,
        "approved_loans": approved_count,
        "disbursed_loans": disbursed_count,
        "approval_conversion_rate": round(approval_conv, 4),
        "approval_to_disbursement_rate": round(disb_conv, 4),
        "overall_funnel_conversion_rate": round(overall_conv, 4),
        "total_requested_amount": round(total_requested, 2),
        "total_funded_amount": round(total_funded, 2),
        "avg_disbursed_loan_amount": round(float(disbursed_df["funded_amount"].mean()), 2) if disbursed_count else 0.0,
        "total_collected_amount": round(total_collected, 2),
        "total_outstanding_balance": round(total_outstanding, 2),
        "collection_efficiency": round(collection_eff, 4),
        "default_count": default_count,
        "default_rate": round(default_rate, 4),
        "avg_interest_rate_pct": round(float(disbursed_df["interest_rate"].mean()), 2) if disbursed_count else 0.0,
        "avg_installment_amount": round(float(disbursed_df["installment_amount"].mean()), 2) if disbursed_count else 0.0,
    }


def compute_funnel_table(df: pd.DataFrame) -> pd.DataFrame:
    """Return stage-by-stage funnel counts, drop-offs, and conversion rates."""
    total_apps = len(df)
    approved = int(df["is_approved"].sum())
    disbursed = int(df["is_disbursed"].sum())

    rows = [
        {
            "stage": "1. Applications Received",
            "loan_count": total_apps,
            "requested_or_funded_usd": round(float(df["loan_amount"].sum()), 2),
            "stage_conversion_pct": 100.0,
            "cumulative_conversion_pct": 100.0,
            "drop_off_count": 0,
        },
        {
            "stage": "2. Approved Loans",
            "loan_count": approved,
            "requested_or_funded_usd": round(float(df.loc[df["is_approved"] == 1, "loan_amount"].sum()), 2),
            "stage_conversion_pct": round(100.0 * approved / max(total_apps, 1), 2),
            "cumulative_conversion_pct": round(100.0 * approved / max(total_apps, 1), 2),
            "drop_off_count": total_apps - approved,
        },
        {
            "stage": "3. Disbursed Loans",
            "loan_count": disbursed,
            "requested_or_funded_usd": round(float(df.loc[df["is_disbursed"] == 1, "funded_amount"].sum()), 2),
            "stage_conversion_pct": round(100.0 * disbursed / max(approved, 1), 2),
            "cumulative_conversion_pct": round(100.0 * disbursed / max(total_apps, 1), 2),
            "drop_off_count": approved - disbursed,
        },
    ]
    return pd.DataFrame(rows)


def summarize_risk_by_dimension(
    disbursed_df: pd.DataFrame, group_col: str, order: list[str] | None = None
) -> pd.DataFrame:
    """Aggregate disbursed loan count, funded exposure, default rate, and collection efficiency."""
    grouped = (
        disbursed_df.groupby(group_col, observed=False)
        .agg(
            disbursed_loans=("loan_id", "count"),
            total_funded_usd=("funded_amount", "sum"),
            total_collected_usd=("total_payment", "sum"),
            total_outstanding_usd=("outstanding_balance", "sum"),
            avg_interest_rate_pct=("interest_rate", "mean"),
            avg_credit_score=("credit_score", "mean"),
            default_count=("default_flag", "sum"),
            default_rate=("default_flag", "mean"),
        )
        .reset_index()
    )
    grouped["default_rate_pct"] = (grouped["default_rate"] * 100.0).round(2)
    grouped["collection_efficiency_pct"] = (
        100.0 * grouped["total_collected_usd"] / grouped["total_funded_usd"].replace(0, np.nan)
    ).round(2)
    for col in ["total_funded_usd", "total_collected_usd", "total_outstanding_usd", "avg_interest_rate_pct", "avg_credit_score"]:
        grouped[col] = grouped[col].round(2)

    if order is not None:
        cat = pd.Categorical(grouped[group_col], categories=order, ordered=True)
        grouped = grouped.assign(_ord=cat).sort_values("_ord").drop(columns=["_ord"]).reset_index(drop=True)
    else:
        grouped = grouped.sort_values("default_rate_pct", ascending=False).reset_index(drop=True)

    return grouped


def compute_monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly application volume, disbursed volume, and MoM disbursement growth."""
    apps_monthly = (
        df.groupby("loan_month")
        .agg(
            applications=("loan_id", "count"),
            approved=("is_approved", "sum"),
            requested_usd=("loan_amount", "sum"),
        )
        .reset_index()
        .rename(columns={"loan_month": "month"})
    )

    disb_df = df[df["is_disbursed"] == 1]
    disb_monthly = (
        disb_df.groupby("disbursement_month")
        .agg(
            disbursed_loans=("loan_id", "count"),
            disbursed_usd=("funded_amount", "sum"),
            collected_usd=("total_payment", "sum"),
            outstanding_usd=("outstanding_balance", "sum"),
            defaults=("default_flag", "sum"),
            default_rate_pct=("default_flag", lambda s: round(100.0 * s.mean(), 2)),
        )
        .reset_index()
        .rename(columns={"disbursement_month": "month"})
    )

    merged = pd.merge(apps_monthly, disb_monthly, on="month", how="outer").sort_values("month").reset_index(drop=True)
    merged["mom_disbursed_usd_pct"] = (merged["disbursed_usd"].pct_change() * 100.0).round(2)
    return merged


def compute_cohort_matrix(disbursed_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute monthly disbursement cohort metrics and repayment ratio by cohort age.

    Returns
    -------
    cohort_summary : pd.DataFrame
        Cohort-level KPIs (loans funded, default rate, collection efficiency, maturity).
    cohort_heatmap_df : pd.DataFrame
        Cohort month x tenure-bucket repayment collection ratio matrix.
    """
    df_c = disbursed_df.copy()
    df_c["disbursement_date"] = pd.to_datetime(df_c["disbursement_date"])
    df_c["last_payment_date"] = pd.to_datetime(df_c["last_payment_date"])
    snapshot_ts = pd.Timestamp("2026-11-30")

    df_c["cohort_month"] = df_c["disbursement_date"].dt.to_period("M").astype(str)
    df_c["months_since_disbursement"] = (
        (snapshot_ts.year - df_c["disbursement_date"].dt.year) * 12
        + (snapshot_ts.month - df_c["disbursement_date"].dt.month)
    )
    df_c["active_repayment_months"] = (
        (df_c["last_payment_date"].dt.year - df_c["disbursement_date"].dt.year) * 12
        + (df_c["last_payment_date"].dt.month - df_c["disbursement_date"].dt.month)
    ).clip(lower=0)

    cohort_summary = (
        df_c.groupby("cohort_month")
        .agg(
            disbursed_loans=("loan_id", "count"),
            total_funded_usd=("funded_amount", "sum"),
            total_collected_usd=("total_payment", "sum"),
            total_outstanding_usd=("outstanding_balance", "sum"),
            defaults=("default_flag", "sum"),
            default_rate_pct=("default_flag", lambda s: round(100.0 * s.mean(), 2)),
            fully_paid_pct=("loan_status", lambda s: round(100.0 * (s == "Fully Paid").mean(), 2)),
            avg_months_seasoned=("months_since_disbursement", "mean"),
        )
        .reset_index()
        .sort_values("cohort_month")
    )
    cohort_summary["collection_efficiency_pct"] = (
        100.0 * cohort_summary["total_collected_usd"] / cohort_summary["total_funded_usd"]
    ).round(2)
    cohort_summary["avg_months_seasoned"] = cohort_summary["avg_months_seasoned"].round(1)

    # Simulate cumulative principal+interest collected at milestone ages (M3, M6, M12, M18, M24)
    # only for cohorts that have reached at least that age as of snapshot_ts (honest right-censoring).
    milestones = [3, 6, 12, 18, 24]
    records = []
    for cohort, grp in df_c.groupby("cohort_month"):
        seasoned = grp["months_since_disbursement"].mean()
        total_funded = grp["funded_amount"].sum()
        row = {"cohort_month": cohort}
        for m in milestones:
            if seasoned >= m:
                # Approximate cumulative payment collected up to month m using scheduled/observed pace
                ratio_m = np.where(
                    grp["active_repayment_months"] >= m,
                    np.minimum(grp["total_payment"], grp["installment_amount"] * m),
                    grp["total_payment"],
                ).sum() / max(total_funded, 1.0)
                row[f"M{m}"] = round(100.0 * ratio_m, 1)
            else:
                row[f"M{m}"] = np.nan
        records.append(row)

    cohort_heatmap_df = pd.DataFrame(records).sort_values("cohort_month").set_index("cohort_month")
    return cohort_summary, cohort_heatmap_df


def generate_all_charts(df: pd.DataFrame, out_dir: Path = FIGURES_DIR) -> list[Path]:
    """Generate all 10 required EDA charts plus funnel and cohort heatmaps."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    disbursed = df[df["is_disbursed"] == 1].copy()
    saved_paths: list[Path] = []

    def _save(fig: plt.Figure, filename: str) -> None:
        path = out_dir / filename
        fig.tight_layout()
        fig.savefig(path, dpi=180, bbox_inches="tight")
        plt.close(fig)
        saved_paths.append(path)

    # 1. Loan Amount Distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.histplot(disbursed["funded_amount"], bins=24, kde=True, color=SLATE_BLUE, ax=ax)
    ax.axvline(disbursed["funded_amount"].mean(), color=CRIMSON, linestyle="--", label=f"Mean: ${disbursed['funded_amount'].mean():,.0f}")
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax.set_title("1. Disbursed Loan Amount Distribution (Synthetic Portfolio)", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Funded Loan Amount (USD)")
    ax.set_ylabel("Number of Loans")
    ax.legend()
    _save(fig, "01_loan_amount_distribution.png")

    # 2. Loan Applications by Month
    monthly = compute_monthly_trends(df)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(monthly["month"], monthly["applications"], marker="o", color=NAVY, linewidth=2.2, label="Applications")
    ax.plot(monthly["month"], monthly["approved"], marker="s", color=TEAL, linewidth=2.0, label="Approved")
    ax.plot(monthly["month"], monthly["disbursed_loans"], marker="^", color=CORAL, linewidth=2.0, label="Disbursed")
    ax.set_title("2. Monthly Loan Applications, Approvals & Disbursements", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Month")
    ax.set_ylabel("Loan Count")
    plt.xticks(rotation=45, ha="right")
    ax.legend()
    _save(fig, "02_loan_applications_by_month.png")

    # 3. Default Rate by Loan Grade
    grade_df = summarize_risk_by_dimension(disbursed, "loan_grade", GRADE_ORDER)
    fig, ax = plt.subplots(figsize=(8.5, 5))
    bars = ax.bar(grade_df["loan_grade"], grade_df["default_rate_pct"], color=sns.color_palette("YlOrRd", len(grade_df)))
    for bar, val in zip(bars, grade_df["default_rate_pct"]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.6, f"{val:.1f}%", ha="center", fontweight="bold")
    ax.set_title("3. Default Rate by Loan Grade", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Loan Grade")
    ax.set_ylabel("Default Rate (%)")
    ax.set_ylim(0, grade_df["default_rate_pct"].max() * 1.18)
    _save(fig, "03_default_rate_by_grade.png")

    # 4. Default Rate by Income Band
    inc_df = summarize_risk_by_dimension(disbursed, "income_band", INCOME_ORDER)
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(inc_df["income_band"], inc_df["default_rate_pct"], color=[CRIMSON, CORAL, SLATE_BLUE, TEAL])
    for bar, val in zip(bars, inc_df["default_rate_pct"]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.4, f"{val:.1f}%", ha="center", fontweight="bold")
    ax.set_title("4. Default Rate by Borrower Income Band", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Annual Income Band")
    ax.set_ylabel("Default Rate (%)")
    ax.set_ylim(0, inc_df["default_rate_pct"].max() * 1.18)
    _save(fig, "04_default_rate_by_income_band.png")

    # 5. Default Rate by Loan Purpose
    purp_df = summarize_risk_by_dimension(disbursed, "loan_purpose").sort_values("default_rate_pct", ascending=True)
    fig, ax = plt.subplots(figsize=(9.5, 5))
    bars = ax.barh(purp_df["loan_purpose"], purp_df["default_rate_pct"], color=SLATE_BLUE)
    for bar, val in zip(bars, purp_df["default_rate_pct"]):
        ax.text(val + 0.3, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", fontweight="bold")
    ax.set_title("5. Default Rate by Loan Purpose", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Default Rate (%)")
    ax.set_xlim(0, purp_df["default_rate_pct"].max() * 1.18)
    _save(fig, "05_default_rate_by_purpose.png")

    # 6. Default Rate by Credit Score Range
    cs_df = summarize_risk_by_dimension(disbursed, "credit_score_band", CREDIT_ORDER)
    fig, ax = plt.subplots(figsize=(9.5, 5))
    bars = ax.bar(cs_df["credit_score_band"], cs_df["default_rate_pct"], color=sns.color_palette("RdYlGn", len(cs_df)))
    for bar, val in zip(bars, cs_df["default_rate_pct"]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.5, f"{val:.1f}%", ha="center", fontweight="bold")
    ax.set_title("6. Default Rate by Credit Score Range", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Credit Score Range")
    ax.set_ylabel("Default Rate (%)")
    ax.set_ylim(0, cs_df["default_rate_pct"].max() * 1.18)
    _save(fig, "06_default_rate_by_credit_score.png")

    # 7. Loan Disbursement Trends (USD Volume)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(monthly["month"], monthly["disbursed_usd"] / 1e6, color=SLATE_BLUE, alpha=0.88)
    ax.set_title("7. Monthly Loan Disbursement Volume ($ Millions)", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Disbursement Month")
    ax.set_ylabel("Funded Volume ($M)")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:.1f}M"))
    plt.xticks(rotation=45, ha="right")
    _save(fig, "07_loan_disbursement_trends.png")

    # 8. Loan Status Distribution
    status_counts = disbursed["loan_status"].value_counts()
    fig, ax = plt.subplots(figsize=(8, 5))
    colors = [TEAL if s == "Fully Paid" else SLATE_BLUE if s == "Current" else AMBER if s == "Late" else CRIMSON for s in status_counts.index]
    bars = ax.bar(status_counts.index, status_counts.values, color=colors)
    for bar, val in zip(bars, status_counts.values):
        pct = 100.0 * val / len(disbursed)
        ax.text(bar.get_x() + bar.get_width() / 2, val + 60, f"{val:,}\n({pct:.1f}%)", ha="center", fontweight="bold")
    ax.set_title("8. Disbursed Loan Status Distribution", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_ylabel("Number of Loans")
    ax.set_ylim(0, status_counts.max() * 1.18)
    _save(fig, "08_loan_status_distribution.png")

    # 9. Outstanding Balance by Loan Grade
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(grade_df["loan_grade"], grade_df["total_outstanding_usd"] / 1e6, color=NAVY)
    for bar, val in zip(bars, grade_df["total_outstanding_usd"] / 1e6):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 0.3, f"${val:.2f}M", ha="center", fontweight="bold")
    ax.set_title("9. Outstanding Principal Balance by Loan Grade ($ Millions)", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Loan Grade")
    ax.set_ylabel("Outstanding Balance ($M)")
    ax.set_ylim(0, (grade_df["total_outstanding_usd"] / 1e6).max() * 1.18)
    _save(fig, "09_outstanding_balance_by_grade.png")

    # 10. Correlation Heatmap
    corr_cols = [
        "loan_amount",
        "funded_amount",
        "annual_income",
        "interest_rate",
        "term_months",
        "debt_to_income",
        "credit_score",
        "total_payment",
        "outstanding_balance",
        "default_flag",
    ]
    corr_mat = disbursed[corr_cols].corr()
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(corr_mat, annot=True, fmt=".2f", cmap="coolwarm", center=0, linewidths=0.5, ax=ax)
    ax.set_title("10. Financial & Credit Feature Correlation Heatmap", fontsize=13, fontweight="bold", color=NAVY)
    _save(fig, "10_correlation_heatmap.png")

    # 11. Cohort Repayment Heatmap
    _, cohort_hm = compute_cohort_matrix(disbursed)
    fig, ax = plt.subplots(figsize=(9, 8))
    sns.heatmap(cohort_hm, annot=True, fmt=".1f", cmap="YlGnBu", linewidths=0.4, cbar_kws={"label": "Collected / Funded (%)"}, ax=ax)
    ax.set_title("11. Monthly Cohort Cumulative Collection Ratio (%) by Loan Age", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Months Since Disbursement")
    ax.set_ylabel("Disbursement Cohort Month")
    _save(fig, "11_cohort_repayment_heatmap.png")

    # 12. Loan Application Funnel
    funnel_df = compute_funnel_table(df)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    y_pos = np.arange(len(funnel_df))
    bars = ax.barh(y_pos, funnel_df["loan_count"], color=[NAVY, SLATE_BLUE, TEAL])
    ax.set_yticks(y_pos)
    ax.set_yticklabels(funnel_df["stage"])
    ax.invert_yaxis()
    for bar, (_, row) in zip(bars, funnel_df.iterrows()):
        ax.text(
            row["loan_count"] + 180,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['loan_count']):,} ({row['cumulative_conversion_pct']:.1f}%)",
            va="center",
            fontweight="bold",
        )
    ax.set_title("12. Loan Origination Funnel (Application -> Approval -> Disbursement)", fontsize=13, fontweight="bold", color=NAVY)
    ax.set_xlabel("Number of Loans")
    ax.set_xlim(0, funnel_df["loan_count"].max() * 1.24)
    _save(fig, "12_loan_application_funnel.png")

    return saved_paths


def run_full_analysis() -> dict:
    """Execute full KPI, risk, funnel, cohort, and visualization pipeline."""
    df = pd.read_csv(CLEANED_PATH)
    disbursed = df[df["is_disbursed"] == 1].copy()

    kpis = compute_portfolio_kpis(df)
    funnel = compute_funnel_table(df)
    by_grade = summarize_risk_by_dimension(disbursed, "loan_grade", GRADE_ORDER)
    by_income = summarize_risk_by_dimension(disbursed, "income_band", INCOME_ORDER)
    by_credit = summarize_risk_by_dimension(disbursed, "credit_score_band", CREDIT_ORDER)
    by_purpose = summarize_risk_by_dimension(disbursed, "loan_purpose")
    by_term = summarize_risk_by_dimension(disbursed, "loan_duration_category")
    by_risk_tier = summarize_risk_by_dimension(disbursed, "borrower_risk_category", RISK_ORDER)
    by_state = summarize_risk_by_dimension(disbursed, "state").sort_values("total_funded_usd", ascending=False)
    monthly = compute_monthly_trends(df)
    cohort_summary, cohort_heatmap = compute_cohort_matrix(disbursed)
    chart_paths = generate_all_charts(df)

    # Save structured summary JSON for reports and validation
    metrics_payload = {
        "kpis": kpis,
        "funnel": funnel.to_dict(orient="records"),
        "by_grade": by_grade.to_dict(orient="records"),
        "by_income": by_income.to_dict(orient="records"),
        "by_credit_score": by_credit.to_dict(orient="records"),
        "by_purpose": by_purpose.to_dict(orient="records"),
        "by_term": by_term.to_dict(orient="records"),
        "by_risk_tier": by_risk_tier.to_dict(orient="records"),
        "top_10_states_by_exposure": by_state.head(10).to_dict(orient="records"),
        "charts_generated": [str(p) for p in chart_paths],
    }
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_DIR / "analysis_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    cohort_summary.to_csv(PROCESSED_DIR / "cohort_summary.csv", index=False)
    cohort_heatmap.to_csv(PROCESSED_DIR / "cohort_repayment_matrix.csv")
    monthly.to_csv(PROCESSED_DIR / "monthly_trends.csv", index=False)

    print("[ANALYSIS COMPLETE]")
    print(f"  Applications: {kpis['total_applications']:,} | Approved: {kpis['approved_loans']:,} | Disbursed: {kpis['disbursed_loans']:,}")
    print(f"  Funded: ${kpis['total_funded_amount']:,.2f} | Collected: ${kpis['total_collected_amount']:,.2f} | Outstanding: ${kpis['total_outstanding_balance']:,.2f}")
    print(f"  Default Rate: {kpis['default_rate']*100:.2f}% | Collection Efficiency: {kpis['collection_efficiency']*100:.2f}%")
    print(f"  Generated {len(chart_paths)} charts in {FIGURES_DIR}")
    return metrics_payload


if __name__ == "__main__":
    run_full_analysis()
