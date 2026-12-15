"""
04_analysis.py
--------------
Stage P9: Python KPI Computation & Publication-Ready Matplotlib Charts.

KPI Methodology & Assumptions (Documented in code per Global Rule D):
    1. Reporting Period: Calendar Year 2025 (2025-01-01 to 2025-12-31, 365 days).
    2. Operational Bed Capacity (BOR Denominator):
         Only beds with bed_status == 'Active' (77 beds) are included in the
         available bed capacity denominator; 'Maintenance' beds (5 beds) are excluded.
         Annual Available Bed-Days = 77 * 365 = 28,105 bed-days.
    3. Length of Stay (ALOS):
         Computed over completed (Discharged) admissions only.
         Same-day discharges (admission_date == discharge_date) count as 1 day
         because the patient occupies a bed for that service day.
    4. Occupied Bed-Days & Daily Census:
         Each admission occupies its assigned bed on calendar days d satisfying:
             admission_date <= d <= occ_end_date
         where occ_end_date = admission_date (same-day), discharge_date - 1 day
         (multi-day discharged), or 2025-12-31 (currently admitted / open stay).
         This guarantees SUM(daily_occupied_beds) == SUM(bed_days) == 100% exact
         reconciliation with Oracle SQL and Power BI DAX.
    5. Snapshot Bed Availability (as of 2025-12-31):
         Occupied Beds = DISTINCT bed_id across Currently Admitted ('Admitted') stays.
         Available Beds = Operational Beds - Occupied Beds.

Outputs:
    - reports/kpis.json
    - reports/charts/01_monthly_admissions_discharges.png
    - reports/charts/02_department_bed_occupancy.png
    - reports/charts/03_department_avg_los.png
    - reports/charts/04_daily_occupancy_peak_load.png
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

REPORT_START = "2025-01-01"
REPORT_END = "2025-12-31"
TOTAL_DAYS_IN_PERIOD = 365

# Consistent clean healthcare palette
PALETTE = {
    "navy": "#1B365D",
    "teal": "#008080",
    "blue": "#2B6CB0",
    "coral": "#DD6B20",
    "crimson": "#C53030",
    "slate": "#4A5568",
    "light_bg": "#F8FAFC",
    "grid": "#E2E8F0",
}


def load_clean_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    depts = pd.read_csv(CLEAN_DIR / "departments_clean.csv")
    beds = pd.read_csv(CLEAN_DIR / "beds_clean.csv")
    patients = pd.read_csv(CLEAN_DIR / "patients_clean.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    admissions = pd.read_csv(CLEAN_DIR / "admissions_clean.csv")
    admissions["los_days"] = pd.to_numeric(admissions["los_days"], errors="coerce")
    admissions["bed_days"] = pd.to_numeric(admissions["bed_days"], errors="raise").astype(int)
    return depts, beds, patients, dim_date, admissions


def compute_daily_occupancy(dim_date: pd.DataFrame, admissions: pd.DataFrame, operational_beds: int) -> pd.DataFrame:
    """Expand admissions across [admission_date, occ_end_date] to obtain exact daily census."""
    date_index = pd.to_datetime(dim_date["full_date"]).dt.date.tolist()
    daily_counts = {d: 0 for d in date_index}
    daily_beds_seen: dict[object, set[str]] = {d: set() for d in date_index}

    ad_dates = pd.to_datetime(admissions["admission_date"]).dt.date
    occ_ends = pd.to_datetime(admissions["occ_end_date"]).dt.date

    for bed_id, ad_d, end_d in zip(admissions["bed_id"], ad_dates, occ_ends):
        for cur in pd.date_range(ad_d, end_d, freq="D").date:
            daily_counts[cur] += 1
            daily_beds_seen[cur].add(bed_id)

    rows = []
    for _, dt_row in dim_date.iterrows():
        d_obj = pd.to_datetime(dt_row["full_date"]).date()
        occ = len(daily_beds_seen[d_obj])
        # Sanity check: physical bed count equals daily admission census (no double-booked beds)
        assert occ == daily_counts[d_obj], f"Bed double-booking found on {d_obj}!"
        bor = round((occ / operational_beds) * 100.0, 2)
        load_cat = "Peak Load (>=85%)" if bor >= 85 else ("High Load (75-84.9%)" if bor >= 75 else "Normal (<75%)")
        rows.append(
            {
                "calendar_date": dt_row["full_date"],
                "year_month": dt_row["year_month"],
                "month_num": int(dt_row["month_num"]),
                "month_name": dt_row["month_name"],
                "month_short": dt_row["month_short"],
                "day_name": dt_row["day_name"],
                "is_weekend": int(dt_row["is_weekend"]),
                "occupied_beds": occ,
                "available_beds": operational_beds - occ,
                "operational_beds": operational_beds,
                "daily_bor_pct": bor,
                "load_category": load_cat,
            }
        )
    return pd.DataFrame(rows)


def compute_all_kpis() -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    depts, beds, patients, dim_date, adm = load_clean_tables()

    total_physical_beds = int(len(beds))
    operational_beds = int((beds["bed_status"] == "Active").sum())
    maintenance_beds = int((beds["bed_status"] == "Maintenance").sum())
    total_available_bed_days = operational_beds * TOTAL_DAYS_IN_PERIOD

    total_admissions = int(len(adm))
    discharged_df = adm[adm["admission_status"] == "Discharged"]
    admitted_df = adm[adm["admission_status"] == "Admitted"]

    total_discharges = int(len(discharged_df))
    currently_admitted = int(len(admitted_df))
    same_day_discharges = int((adm["is_same_day_discharge"] == 1).sum())
    occupied_beds_snapshot = int(admitted_df["bed_id"].nunique())
    available_beds_snapshot = operational_beds - occupied_beds_snapshot
    snapshot_bor_pct = round((occupied_beds_snapshot / operational_beds) * 100.0, 2)

    alos_overall = round(float(discharged_df["los_days"].mean()), 2)
    total_bed_days = int(adm["bed_days"].sum())
    bor_overall_pct = round((total_bed_days / total_available_bed_days) * 100.0, 2)

    # Department-wise KPIs
    dept_rows = []
    for _, d_row in depts.iterrows():
        did = d_row["department_id"]
        dname = d_row["department_name"]
        d_beds = beds[beds["department_id"] == did]
        d_op_beds = int((d_beds["bed_status"] == "Active").sum())
        d_maint_beds = int((d_beds["bed_status"] == "Maintenance").sum())
        d_avail_bd = d_op_beds * TOTAL_DAYS_IN_PERIOD

        d_adm = adm[adm["department_id"] == did]
        d_disc = d_adm[d_adm["admission_status"] == "Discharged"]
        d_open = d_adm[d_adm["admission_status"] == "Admitted"]
        d_occ_snap = int(d_open["bed_id"].nunique())
        d_occ_bd = int(d_adm["bed_days"].sum())
        d_bor = round((d_occ_bd / d_avail_bd) * 100.0, 2) if d_avail_bd > 0 else 0.0
        d_alos = round(float(d_disc["los_days"].mean()), 2) if not d_disc.empty else 0.0

        dept_rows.append(
            {
                "department_id": did,
                "department_name": dname,
                "total_beds": int(len(d_beds)),
                "operational_beds": d_op_beds,
                "maintenance_beds": d_maint_beds,
                "total_admissions": int(len(d_adm)),
                "total_discharges": int(len(d_disc)),
                "currently_admitted": int(len(d_open)),
                "occupied_beds_snapshot": d_occ_snap,
                "available_beds_snapshot": d_op_beds - d_occ_snap,
                "snapshot_occupancy_pct": round((d_occ_snap / d_op_beds) * 100.0, 2) if d_op_beds > 0 else 0.0,
                "avg_los_days": d_alos,
                "occupied_bed_days": d_occ_bd,
                "available_bed_days": d_avail_bd,
                "bor_pct": d_bor,
            }
        )
    dept_df = pd.DataFrame(dept_rows).sort_values("bor_pct", ascending=False).reset_index(drop=True)

    # Daily & Monthly KPIs
    daily_df = compute_daily_occupancy(dim_date, adm, operational_beds)

    adm_by_ym = adm.assign(ym=adm["admission_date"].str.slice(0, 7)).groupby("ym")["admission_id"].count().to_dict()
    disc_by_ym = (
        discharged_df.assign(ym=discharged_df["discharge_date"].str.slice(0, 7))
        .groupby("ym")["admission_id"]
        .count()
        .to_dict()
    )

    monthly_grouped = (
        daily_df.groupby(["year_month", "month_num", "month_name", "month_short"], as_index=False)
        .agg(
            days_in_month=("calendar_date", "count"),
            occupied_bed_days=("occupied_beds", "sum"),
            avg_daily_occupied=("occupied_beds", "mean"),
            peak_daily_occupied=("occupied_beds", "max"),
        )
        .sort_values("month_num")
        .reset_index(drop=True)
    )
    monthly_grouped["monthly_admissions"] = monthly_grouped["year_month"].map(lambda ym: int(adm_by_ym.get(ym, 0)))
    monthly_grouped["monthly_discharges"] = monthly_grouped["year_month"].map(lambda ym: int(disc_by_ym.get(ym, 0)))
    monthly_grouped["net_patient_flow"] = monthly_grouped["monthly_admissions"] - monthly_grouped["monthly_discharges"]
    monthly_grouped["available_bed_days"] = monthly_grouped["days_in_month"] * operational_beds
    monthly_grouped["monthly_bor_pct"] = (
        (monthly_grouped["occupied_bed_days"] / monthly_grouped["available_bed_days"]) * 100.0
    ).round(2)
    monthly_grouped["prev_month_admissions"] = monthly_grouped["monthly_admissions"].shift(1)
    monthly_grouped["mom_admission_diff"] = monthly_grouped["monthly_admissions"] - monthly_grouped["prev_month_admissions"]
    monthly_grouped["mom_admission_pct_change"] = (
        (monthly_grouped["mom_admission_diff"] / monthly_grouped["prev_month_admissions"]) * 100.0
    ).round(2)

    # Peak-load analysis
    peak_sorted = daily_df.sort_values(["occupied_beds", "calendar_date"], ascending=[False, True]).reset_index(drop=True)
    low_sorted = daily_df.sort_values(["occupied_beds", "calendar_date"], ascending=[True, True]).reset_index(drop=True)

    # Admission type distribution
    adm_type_counts = {str(k): int(v) for k, v in adm["admission_type"].value_counts().to_dict().items()}

    kpis = {
        "metadata": {
            "dataset_label": "SYNTHETIC",
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "reporting_period_start": REPORT_START,
            "reporting_period_end": REPORT_END,
            "total_days": TOTAL_DAYS_IN_PERIOD,
            "unique_patients": int(len(patients)),
        },
        "summary_kpis": {
            "total_admissions": total_admissions,
            "total_discharges": total_discharges,
            "currently_admitted_patients": currently_admitted,
            "same_day_discharges": same_day_discharges,
            "average_length_of_stay_days": alos_overall,
            "total_bed_days": total_bed_days,
            "total_available_bed_days": total_available_bed_days,
            "bed_occupancy_rate_pct": bor_overall_pct,
            "total_physical_beds": total_physical_beds,
            "operational_beds": operational_beds,
            "maintenance_beds": maintenance_beds,
            "occupied_beds_snapshot": occupied_beds_snapshot,
            "available_beds": available_beds_snapshot,
            "snapshot_occupancy_pct": snapshot_bor_pct,
        },
        "admission_type_breakdown": adm_type_counts,
        "department_wise_occupancy": dept_df.to_dict(orient="records"),
        "monthly_admissions": json.loads(monthly_grouped.to_json(orient="records")),
        "peak_load_days": {
            "max_daily_occupied_beds": int(peak_sorted.loc[0, "occupied_beds"]),
            "peak_daily_bor_pct": float(peak_sorted.loc[0, "daily_bor_pct"]),
            "peak_date": str(peak_sorted.loc[0, "calendar_date"]),
            "lowest_daily_occupied_beds": int(low_sorted.loc[0, "occupied_beds"]),
            "lowest_daily_bor_pct": float(low_sorted.loc[0, "daily_bor_pct"]),
            "lowest_date": str(low_sorted.loc[0, "calendar_date"]),
            "average_daily_occupied_beds": round(float(daily_df["occupied_beds"].mean()), 2),
            "peak_load_days_ge_85_pct": int((daily_df["daily_bor_pct"] >= 85.0).sum()),
            "high_load_days_75_to_85_pct": int(
                ((daily_df["daily_bor_pct"] >= 75.0) & (daily_df["daily_bor_pct"] < 85.0)).sum()
            ),
            "top_10_peak_days": peak_sorted.head(10)[
                ["calendar_date", "day_name", "occupied_beds", "available_beds", "daily_bor_pct", "load_category"]
            ].to_dict(orient="records"),
        },
    }
    return kpis, dept_df, monthly_grouped, daily_df


def style_axes(ax: plt.Axes) -> None:
    ax.set_facecolor(PALETTE["light_bg"])
    ax.grid(True, linestyle="--", linewidth=0.6, alpha=0.75, color=PALETTE["grid"])
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def generate_charts(kpis: dict, dept_df: pd.DataFrame, monthly_df: pd.DataFrame, daily_df: pd.DataFrame) -> list[Path]:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []
    plt.rcParams.update({"font.sans-serif": "DejaVu Sans", "axes.titlesize": 13, "axes.labelsize": 10})

    # Chart 1: Monthly Admission and Discharge Trend
    fig, ax = plt.subplots(figsize=(11, 5.5), dpi=300)
    style_axes(ax)
    x = np.arange(len(monthly_df))
    ax.plot(
        x,
        monthly_df["monthly_admissions"],
        marker="o",
        linewidth=2.5,
        color=PALETTE["navy"],
        label="Monthly Admissions",
    )
    ax.plot(
        x,
        monthly_df["monthly_discharges"],
        marker="s",
        linewidth=2.3,
        linestyle="--",
        color=PALETTE["teal"],
        label="Monthly Discharges",
    )
    ax.fill_between(
        x,
        monthly_df["monthly_admissions"],
        monthly_df["monthly_discharges"],
        alpha=0.12,
        color=PALETTE["blue"],
        label="Net Patient Flow Spread",
    )
    for idx, (adm_v, disc_v) in enumerate(zip(monthly_df["monthly_admissions"], monthly_df["monthly_discharges"])):
        if adm_v >= disc_v:
            adm_off, disc_off = 9, -13
        else:
            adm_off, disc_off = -13, 9
        ax.annotate(f"{int(adm_v)}", (idx, adm_v), textcoords="offset points", xytext=(0, adm_off), ha="center", fontsize=8, color=PALETTE["navy"], fontweight="bold")
        ax.annotate(f"{int(disc_v)}", (idx, disc_v), textcoords="offset points", xytext=(0, disc_off), ha="center", fontsize=8, color=PALETTE["teal"])
    ax.set_xticks(x)
    ax.set_xticklabels(monthly_df["month_short"])
    ax.set_title("Monthly Hospital Admissions & Discharges Trend (CY 2025)", fontweight="bold", pad=28)
    ax.set_xlabel("Month (2025)")
    ax.set_ylabel("Number of Patients")
    ymin = max(0, int(min(monthly_df["monthly_admissions"].min(), monthly_df["monthly_discharges"].min()) - 25))
    ymax = int(max(monthly_df["monthly_admissions"].max(), monthly_df["monthly_discharges"].max()) + 28)
    ax.set_ylim(ymin, ymax)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3, frameon=True, facecolor="white", fontsize=9)
    fig.tight_layout()
    p1 = CHARTS_DIR / "01_monthly_admissions_discharges.png"
    fig.savefig(p1, dpi=300)
    plt.close(fig)
    saved_paths.append(p1)

    # Chart 2: Department-wise Bed Occupancy Rate (%)
    fig, ax = plt.subplots(figsize=(10.5, 5.8), dpi=300)
    style_axes(ax)
    d_plot = dept_df.sort_values("bor_pct", ascending=True)
    bar_colors = [
        PALETTE["crimson"] if v >= 85 else (PALETTE["coral"] if v >= 75 else PALETTE["blue"])
        for v in d_plot["bor_pct"]
    ]
    bars = ax.barh(d_plot["department_name"], d_plot["bor_pct"], color=bar_colors, height=0.58)
    ax.axvline(85.0, color=PALETTE["crimson"], linestyle="--", linewidth=1.6, label="85% Critical Capacity Threshold", zorder=2)
    overall_bor = kpis["summary_kpis"]["bed_occupancy_rate_pct"]
    ax.axvline(overall_bor, color=PALETTE["navy"], linestyle=":", linewidth=1.7, label=f"Hospital Overall BOR ({overall_bor:.2f}%)", zorder=2)
    for bar, (_, row) in zip(bars, d_plot.iterrows()):
        w = bar.get_width()
        ax.text(
            w + 1.0,
            bar.get_y() + bar.get_height() / 2,
            f"{w:.2f}% ({int(row['operational_beds'])} beds)",
            va="center",
            fontsize=9,
            fontweight="bold",
            color=PALETTE["slate"],
            bbox={"boxstyle": "round,pad=0.15", "facecolor": PALETTE["light_bg"], "edgecolor": "none", "alpha": 0.92},
            zorder=4,
        )
    ax.set_xlim(0, max(108, d_plot["bor_pct"].max() + 24))
    ax.set_title("Department-Wise Bed Occupancy Rate (BOR %) — CY 2025", fontweight="bold", pad=28)
    ax.set_xlabel("Bed Occupancy Rate (%)")
    ax.set_ylabel("Hospital Department")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=True, facecolor="white", fontsize=9)
    fig.tight_layout()
    p2 = CHARTS_DIR / "02_department_bed_occupancy.png"
    fig.savefig(p2, dpi=300)
    plt.close(fig)
    saved_paths.append(p2)

    # Chart 3: Average Length of Stay (ALOS) by Department
    fig, ax = plt.subplots(figsize=(10.5, 5.5), dpi=300)
    style_axes(ax)
    alos_plot = dept_df.sort_values("avg_los_days", ascending=False)
    bars = ax.bar(alos_plot["department_name"], alos_plot["avg_los_days"], color=PALETTE["teal"], width=0.55)
    overall_alos = kpis["summary_kpis"]["average_length_of_stay_days"]
    ax.axhline(overall_alos, color=PALETTE["crimson"], linestyle="--", linewidth=1.7, label=f"Hospital Overall ALOS ({overall_alos:.2f} days)")
    for bar, val in zip(bars, alos_plot["avg_los_days"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + 0.12,
            f"{val:.2f} d",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color=PALETTE["navy"],
        )
    ax.set_ylim(0, alos_plot["avg_los_days"].max() + 1.1)
    ax.set_title("Average Length of Stay (ALOS) by Department (Completed Stays, 2025)", fontweight="bold", pad=14)
    ax.set_xlabel("Hospital Department")
    ax.set_ylabel("Average Length of Stay (Days)")
    plt.xticks(rotation=15, ha="right")
    ax.legend(loc="upper right", frameon=True, facecolor="white")
    fig.tight_layout()
    p3 = CHARTS_DIR / "03_department_avg_los.png"
    fig.savefig(p3, dpi=300)
    plt.close(fig)
    saved_paths.append(p3)

    # Chart 4: Daily Bed Occupancy & Peak-Load Analysis
    fig, ax = plt.subplots(figsize=(12, 5.5), dpi=300)
    style_axes(ax)
    dates = pd.to_datetime(daily_df["calendar_date"])
    bor_series = daily_df["daily_bor_pct"]
    rolling_7 = bor_series.rolling(window=7, min_periods=1).mean()

    ax.plot(dates, bor_series, color="#63B3ED", linewidth=1.1, alpha=0.85, label="Daily Bed Occupancy (%)")
    ax.plot(dates, rolling_7, color=PALETTE["navy"], linewidth=2.2, label="7-Day Rolling Average (%)")
    ax.axhline(85.0, color=PALETTE["crimson"], linestyle="--", linewidth=1.5, label="85% Peak-Load Threshold")

    peak_mask = bor_series >= 85.0
    if peak_mask.any():
        ax.scatter(
            dates[peak_mask],
            bor_series[peak_mask],
            color=PALETTE["crimson"],
            s=28,
            zorder=5,
            label=f"Peak-Load Days (n={int(peak_mask.sum())})",
        )

    # Annotate absolute peak date safely in upper whitespace
    top_idx = int(bor_series.idxmax())
    ax.annotate(
        f"Peak: {bor_series.iloc[top_idx]:.1f}% ({daily_df['calendar_date'].iloc[top_idx]})",
        xy=(dates.iloc[top_idx], bor_series.iloc[top_idx]),
        xytext=(-145, 14),
        textcoords="offset points",
        arrowprops={"arrowstyle": "->", "color": PALETTE["crimson"], "lw": 1.3},
        fontsize=8.5,
        fontweight="bold",
        color=PALETTE["crimson"],
        bbox={"boxstyle": "round,pad=0.28", "facecolor": "white", "edgecolor": PALETTE["crimson"], "alpha": 0.95},
    )

    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_ylim(max(0, bor_series.min() - 10), min(109, bor_series.max() + 14))
    ax.set_title(
        f"Daily Bed Occupancy Rate & Peak-Load Analysis (CY 2025 | {kpis['summary_kpis']['operational_beds']} Operational Beds)",
        fontweight="bold",
        pad=14,
    )
    ax.set_xlabel("Date (2025)")
    ax.set_ylabel("Daily Bed Occupancy Rate (%)")
    ax.legend(loc="lower left", ncol=2, frameon=True, facecolor="white", fontsize=8.5)
    fig.tight_layout()
    p4 = CHARTS_DIR / "04_daily_occupancy_peak_load.png"
    fig.savefig(p4, dpi=300)
    plt.close(fig)
    saved_paths.append(p4)

    return saved_paths


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    kpis, dept_df, monthly_df, daily_df = compute_all_kpis()

    with open(REPORTS_DIR / "kpis.json", "w", encoding="utf-8") as f:
        json.dump(kpis, f, indent=2)

    charts = generate_charts(kpis, dept_df, monthly_df, daily_df)

    s = kpis["summary_kpis"]
    print("KPI Analysis complete (SYNTHETIC DATA):")
    print(f"  - Total Admissions: {s['total_admissions']}")
    print(f"  - Total Discharges: {s['total_discharges']}")
    print(f"  - Currently Admitted: {s['currently_admitted_patients']} (Occupied Beds: {s['occupied_beds_snapshot']})")
    print(f"  - Available Beds (2025-12-31): {s['available_beds']} / {s['operational_beds']} operational")
    print(f"  - Overall ALOS: {s['average_length_of_stay_days']} days")
    print(f"  - Total Occupied Bed-Days: {s['total_bed_days']} / {s['total_available_bed_days']} ({s['bed_occupancy_rate_pct']}%)")
    print(f"  - Charts generated: {len(charts)}")


if __name__ == "__main__":
    main()
