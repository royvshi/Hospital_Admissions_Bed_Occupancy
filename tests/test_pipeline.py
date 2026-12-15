"""
test_pipeline.py
----------------
Stage P15: Automated End-to-End Pipeline & Data Quality Validation Suite.

Verifies all 13 mandatory checks across cleaned CSV tables, SQL query results,
Python KPI JSON outputs, and the 20-patient manual LOS verification table.
Saves structured PASS/FAIL results to reports/test_results.csv.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REF_DIR = PROJECT_ROOT / "data" / "reference"
REPORTS_DIR = PROJECT_ROOT / "reports"
SQL_RESULTS_DIR = REPORTS_DIR / "sql_results"


def run_all_checks() -> pd.DataFrame:
    depts = pd.read_csv(CLEAN_DIR / "departments_clean.csv")
    beds = pd.read_csv(CLEAN_DIR / "beds_clean.csv")
    patients = pd.read_csv(CLEAN_DIR / "patients_clean.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    adm = pd.read_csv(CLEAN_DIR / "admissions_clean.csv", dtype={"discharge_date": str})
    overlap_audit = pd.read_csv(CLEAN_DIR / "overlap_audit.csv")
    manual_20 = pd.read_csv(REF_DIR / "manual_los_verification_20_patients.csv")

    with open(REPORTS_DIR / "kpis.json", "r", encoding="utf-8") as f:
        kpis = json.load(f)

    q1 = pd.read_csv(SQL_RESULTS_DIR / "q1_total_admissions.csv")
    q2 = pd.read_csv(SQL_RESULTS_DIR / "q2_average_length_of_stay.csv")
    q3 = pd.read_csv(SQL_RESULTS_DIR / "q3_department_bed_occupancy.csv")
    q4 = pd.read_csv(SQL_RESULTS_DIR / "q4_monthly_admissions_discharges.csv")
    q5 = pd.read_csv(SQL_RESULTS_DIR / "q5_daily_occupancy_peak_load.csv")

    adm["los_days_num"] = pd.to_numeric(adm["los_days"], errors="coerce")
    adm["bed_days_num"] = pd.to_numeric(adm["bed_days"], errors="raise").astype(int)

    results: list[dict] = []

    def record(name: str, expected: str, actual: str, passed: bool, remarks: str) -> None:
        results.append(
            {
                "test_case": name,
                "expected_result": expected,
                "actual_result": actual,
                "status": "PASS" if passed else "FAIL",
                "remarks": remarks,
            }
        )

    # 1. No duplicate primary keys
    pk_dups = (
        int(depts["department_id"].duplicated().sum())
        + int(beds["bed_id"].duplicated().sum())
        + int(patients["patient_id"].duplicated().sum())
        + int(dim_date["date_key"].duplicated().sum())
        + int(adm["admission_id"].duplicated().sum())
    )
    record(
        "1. No duplicate primary keys",
        "0 duplicate PKs across all 5 cleaned tables",
        f"{pk_dups} duplicate PKs found",
        pk_dups == 0,
        "Checked department_id, bed_id, patient_id, date_key, and admission_id",
    )

    # 2. No missing required fields
    req_adm_cols = [
        "admission_id", "patient_id", "department_id", "department_name",
        "bed_id", "admission_date", "occ_end_date", "admission_type",
        "admission_status", "is_same_day_discharge", "bed_days",
    ]
    missing_req = (
        int(depts.isna().sum().sum())
        + int(beds.isna().sum().sum())
        + int(patients.isna().sum().sum())
        + int(adm[req_adm_cols].isna().sum().sum())
        + int((adm["admission_id"].astype(str).str.strip() == "").sum())
    )
    record(
        "2. No missing required fields",
        "0 missing required fields across dimensions and fact table",
        f"{missing_req} missing required cells",
        missing_req == 0,
        "Validated non-null required attributes (discharge_date & los_days legitimately nullable for open stays)",
    )

    # 3. Valid admission dates
    ad_parsed = pd.to_datetime(adm["admission_date"], format="%Y-%m-%d", errors="coerce")
    bad_ad = int(
        ad_parsed.isna().sum()
        + (ad_parsed < pd.Timestamp("2025-01-01")).sum()
        + (ad_parsed > pd.Timestamp("2025-12-31")).sum()
    )
    record(
        "3. Valid admission dates",
        "0 invalid or out-of-range admission dates (2025-01-01..2025-12-31)",
        f"{bad_ad} invalid admission dates",
        bad_ad == 0,
        f"Checked {len(adm)} cleaned admission rows",
    )

    # 4. Valid discharge dates
    disch_mask = adm["admission_status"] == "Discharged"
    dc_parsed = pd.to_datetime(adm.loc[disch_mask, "discharge_date"], format="%Y-%m-%d", errors="coerce")
    bad_dc = int(
        dc_parsed.isna().sum()
        + (dc_parsed < ad_parsed[disch_mask]).sum()
        + (dc_parsed > pd.Timestamp("2025-12-31")).sum()
    )
    record(
        "4. Valid discharge dates",
        "0 invalid discharge dates or negative stays on discharged records",
        f"{bad_dc} invalid discharge dates",
        bad_dc == 0,
        f"Verified {int(disch_mask.sum())} discharged records have discharge_date >= admission_date",
    )

    # 5. Same-day discharge handling
    sd_rows = adm[adm["is_same_day_discharge"] == 1]
    sd_mismatch = int(
        ((adm["admission_date"] == adm["discharge_date"].fillna("")) != (adm["is_same_day_discharge"] == 1)).sum()
        + (sd_rows["los_days_num"] != 1).sum()
        + (sd_rows["bed_days_num"] != 1).sum()
    )
    record(
        "5. Same-day discharge handling",
        "All same-day discharges flagged = 1 with los_days = 1 and bed_days = 1",
        f"{len(sd_rows)} same-day discharges, {sd_mismatch} mismatches",
        len(sd_rows) > 0 and sd_mismatch == 0,
        "Confirmed 1 bed-day healthcare convention for same-day stays",
    )

    # 6. Missing discharge date handling (open admissions)
    open_rows = adm[adm["admission_status"] == "Admitted"]
    open_bad = int(
        (open_rows["discharge_date"].fillna("").str.strip() != "").sum()
        + open_rows["los_days_num"].notna().sum()
        + (open_rows["occ_end_date"] != "2025-12-31").sum()
    )
    # Check non-open rows all have discharge_date
    closed_blank = int((adm.loc[disch_mask, "discharge_date"].fillna("").str.strip() == "").sum())
    record(
        "6. Missing discharge date handling",
        "All missing discharge dates classified as Admitted with NULL los_days and occ_end_date=2025-12-31",
        f"{len(open_rows)} open stays, {open_bad + closed_blank} classification errors",
        len(open_rows) > 0 and (open_bad + closed_blank) == 0,
        "Distinguished currently admitted patients from invalid records",
    )

    # 7. Overlapping patient stays & bed stays resolved
    # Check 0 overlaps remain in clean data
    adm_sorted = adm.sort_values(["admission_date", "admission_id"]).copy()
    bed_overlaps_clean = 0
    last_bed: dict[str, date] = {}
    for _, r in adm_sorted.iterrows():
        ad_d = date.fromisoformat(r["admission_date"])
        end_d = date.fromisoformat(r["occ_end_date"])
        bid = r["bed_id"]
        if bid in last_bed and ad_d <= last_bed[bid]:
            bed_overlaps_clean += 1
        last_bed[bid] = max(last_bed.get(bid, date.min), end_d)

    pat_overlaps_clean = 0
    last_pat: dict[str, date] = {}
    for _, r in adm_sorted.iterrows():
        ad_d = date.fromisoformat(r["admission_date"])
        end_d = date.fromisoformat(r["occ_end_date"])
        pid = r["patient_id"]
        if pid in last_pat and ad_d <= last_pat[pid]:
            pat_overlaps_clean += 1
        last_pat[pid] = max(last_pat.get(pid, date.min), end_d)

    audited_bed_ov = int((overlap_audit["overlap_type"] == "BED_OVERLAP").sum())
    audited_pat_ov = int((overlap_audit["overlap_type"] == "PATIENT_OVERLAP").sum())
    ov_ok = (bed_overlaps_clean == 0) and (pat_overlaps_clean == 0) and (audited_bed_ov >= 6) and (audited_pat_ov >= 4)
    record(
        "7. Overlapping patient & bed stays",
        "0 overlaps in clean table; >=6 bed overlaps and >=4 patient overlaps caught in overlap_audit.csv",
        f"clean_bed_ov={bed_overlaps_clean}, clean_pat_ov={pat_overlaps_clean}; audited=({audited_bed_ov} bed, {audited_pat_ov} pat)",
        ov_ok,
        "Verified no physical bed or patient is double-counted after cleaning",
    )

    # 8. Valid foreign key relationships
    fk_bad = (
        int((~adm["patient_id"].isin(set(patients["patient_id"]))).sum())
        + int((~adm["department_id"].isin(set(depts["department_id"]))).sum())
        + int((~adm["bed_id"].isin(set(beds["bed_id"]))).sum())
        + int((~beds["department_id"].isin(set(depts["department_id"]))).sum())
    )
    record(
        "8. Valid foreign key relationships",
        "0 orphan foreign keys across admissions and beds",
        f"{fk_bad} FK violations",
        fk_bad == 0,
        "Verified patient_id, department_id, and bed_id referential integrity",
    )

    # 9. Valid bed and department relationships
    merged_bd = adm.merge(beds[["bed_id", "department_id", "bed_status"]], on="bed_id", suffixes=("_adm", "_bed"))
    merged_bd = merged_bd.merge(depts[["department_id", "department_name"]], left_on="department_id_adm", right_on="department_id", suffixes=("", "_master"))
    bed_dept_bad = int(
        (merged_bd["department_id_adm"] != merged_bd["department_id_bed"]).sum()
        + (merged_bd["bed_status"] != "Active").sum()
        + (merged_bd["department_name"] != merged_bd["department_name_master"]).sum()
    )
    record(
        "9. Valid bed and department relationships",
        "All admissions use Active beds in matching departments with standardized names",
        f"{bed_dept_bad} bed-department or standardization violations",
        bed_dept_bad == 0,
        "Checked bed_status == 'Active', matching department_id, and canonical department_name",
    )

    # 10. Python total equals SQL total
    py_s = kpis["summary_kpis"]
    sql_tot = int(q1.loc[0, "total_admissions"])
    sql_disc = int(q1.loc[0, "total_discharges"])
    sql_curr = int(q1.loc[0, "currently_admitted"])
    sql_bd = int(q1.loc[0, "total_occupied_bed_days"])
    sql_monthly_bd = int(q4["occupied_bed_days"].sum())
    totals_match = (
        (py_s["total_admissions"] == sql_tot)
        and (py_s["total_discharges"] == sql_disc)
        and (py_s["currently_admitted_patients"] == sql_curr)
        and (py_s["total_bed_days"] == sql_bd == sql_monthly_bd)
    )
    record(
        "10. Python total equals SQL total",
        f"Admissions={py_s['total_admissions']}, Discharges={py_s['total_discharges']}, Open={py_s['currently_admitted_patients']}, BedDays={py_s['total_bed_days']}",
        f"SQL Adm={sql_tot}, Disc={sql_disc}, Open={sql_curr}, BedDays={sql_bd} (MonthlySum={sql_monthly_bd})",
        totals_match,
        "Cross-checked Python kpis.json against SQL queries q1 and q4",
    )

    # 11. Average length of stay is correct
    sql_alos_all = float(q2.loc[q2["department_name"] == "ALL DEPARTMENTS", "avg_length_of_stay_days"].iloc[0])
    py_alos_all = float(py_s["average_length_of_stay_days"])
    # Also check department-level ALOS exact match
    py_dept_alos = {d["department_name"]: float(d["avg_los_days"]) for d in kpis["department_wise_occupancy"]}
    sql_dept_alos = {
        r["department_name"]: float(r["avg_length_of_stay_days"])
        for _, r in q2[q2["department_name"] != "ALL DEPARTMENTS"].iterrows()
    }
    dept_alos_diff = sum(abs(py_dept_alos[k] - sql_dept_alos[k]) for k in py_dept_alos)
    alos_ok = abs(py_alos_all - sql_alos_all) < 1e-6 and dept_alos_diff < 1e-6
    record(
        "11. Average length of stay is correct",
        f"Python ALOS={py_alos_all} days matches SQL overall and all 6 departments",
        f"SQL ALOS={sql_alos_all} days; dept total diff={dept_alos_diff:.4f}",
        alos_ok,
        "Verified same-day=1 day rule and open-stay exclusion from ALOS denominator",
    )

    # 12. Bed occupancy calculation is correct
    sql_dept_bor_sum_bd = int(q3["occupied_bed_days"].sum())
    sql_daily_sum_occ = int(q5["occupied_beds"].sum())
    sql_overall_bor = round((sql_dept_bor_sum_bd / int(q3["available_bed_days"].sum())) * 100.0, 2)
    py_overall_bor = float(py_s["bed_occupancy_rate_pct"])

    py_dept_bor = {d["department_name"]: float(d["bor_pct"]) for d in kpis["department_wise_occupancy"]}
    sql_dept_bor = {r["department_name"]: float(r["bed_occupancy_rate_pct"]) for _, r in q3.iterrows()}
    dept_bor_diff = sum(abs(py_dept_bor[k] - sql_dept_bor[k]) for k in py_dept_bor)

    bor_ok = (
        abs(py_overall_bor - sql_overall_bor) < 1e-6
        and dept_bor_diff < 1e-6
        and sql_daily_sum_occ == py_s["total_bed_days"]
    )
    record(
        "12. Bed occupancy calculation is correct",
        f"BOR={py_overall_bor}%, SumDailyOcc={py_s['total_bed_days']} bed-days across Python & SQL",
        f"SQL BOR={sql_overall_bor}%, SumDailyOcc={sql_daily_sum_occ}, DeptDiff={dept_bor_diff:.4f}",
        bor_ok,
        "Verified exact identity SUM(daily occupied beds) == SUM(bed_days) and dept BOR parity",
    )

    # 13. Manual verification of 20 patients
    manual_pass_cnt = 0
    for _, r in manual_20.iterrows():
        ad_d = date.fromisoformat(str(r["admission_date"]))
        dc_raw = "" if pd.isna(r["discharge_date"]) else str(r["discharge_date"]).strip()
        if dc_raw:
            dc_d = date.fromisoformat(dc_raw)
            expected_los = 1 if dc_d == ad_d else (dc_d - ad_d).days
            actual_los = int(r["script_los_days"])
            if expected_los == actual_los and str(r["match_status"]) == "PASS":
                manual_pass_cnt += 1
        else:
            expected_bd = (date(2025, 12, 31) - ad_d).days + 1
            if pd.isna(r["script_los_days"]) and int(r["script_bed_days"]) == expected_bd and str(r["match_status"]) == "PASS":
                manual_pass_cnt += 1

    record(
        "13. Manual verification of 20 patients",
        "20 / 20 sample patients pass manual date-arithmetic verification",
        f"{manual_pass_cnt} / {len(manual_20)} passed",
        len(manual_20) == 20 and manual_pass_cnt == 20,
        "Independently recomputed LOS & bed-days for 12 multi-day, 4 same-day, and 4 open stays",
    )

    return pd.DataFrame(results)


def test_full_pipeline() -> None:
    """Pytest entrypoint verifying every check passes."""
    df = run_all_checks()
    failed = df[df["status"] != "PASS"]
    assert failed.empty, f"Failed pipeline tests:\n{failed.to_string(index=False)}"


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df = run_all_checks()
    df.to_csv(REPORTS_DIR / "test_results.csv", index=False)

    print("=== Automated Pipeline Validation Results (P15) ===")
    for _, r in df.iterrows():
        print(f"[{r['status']}] {r['test_case']} -> {r['actual_result']}")

    passed_n = int((df["status"] == "PASS").sum())
    total_n = int(len(df))
    print(f"\nSummary: {passed_n}/{total_n} tests PASSED. Saved to reports/test_results.csv.")
    if passed_n != total_n:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
