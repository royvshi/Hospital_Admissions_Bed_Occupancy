"""
02_clean_data.py
----------------
Stage P6: Python Data Cleaning & Data Quality Auditing Pipeline.

Reads raw CSV files from data/raw/ (without modifying originals), applies
validation, standardization, open-admission classification, same-day discharge
handling, and overlap detection, and writes cleaned tables to data/clean/ plus
an audit log to reports/data_quality_report.csv.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REF_DIR = PROJECT_ROOT / "data" / "reference"
REPORTS_DIR = PROJECT_ROOT / "reports"

REPORT_START = date(2025, 1, 1)
REPORT_END = date(2025, 12, 31)

DEPT_SYNONYMS = {
    "general medicine": "General Medicine",
    "gen medicine": "General Medicine",
    "gen. med.": "General Medicine",
    "general surgery": "General Surgery",
    "gen surgery": "General Surgery",
    "intensive care unit": "Intensive Care Unit",
    "intensive care": "Intensive Care Unit",
    "icu": "Intensive Care Unit",
    "emergency": "Emergency",
    "emergency dept": "Emergency",
    "er": "Emergency",
    "pediatrics": "Pediatrics",
    "paediatrics": "Pediatrics",
    "peds": "Pediatrics",
    "cardiology": "Cardiology",
    "cardilogy": "Cardiology",
    "cardiac": "Cardiology",
}

VALID_ADMISSION_TYPES = {"Emergency", "Elective", "Urgent", "Referral"}


def parse_flexible_date(val: object) -> tuple[date | None, bool, str]:
    """
    Parse date strings supporting ISO (YYYY-MM-DD) and DD/MM/YYYY.
    Returns (parsed_date, was_non_iso, status) where status is 'OK', 'BLANK', or 'INVALID'.
    """
    if pd.isna(val) or str(val).strip() == "":
        return None, False, "BLANK"
    text = str(val).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return date.fromisoformat(text), False, "OK"
        except ValueError:
            return None, False, "INVALID"
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", text):
        try:
            day_s, mon_s, yr_s = text.split("/")
            return date(int(yr_s), int(mon_s), int(day_s)), True, "OK"
        except ValueError:
            return None, True, "INVALID"
    return None, False, "INVALID"


def standardize_gender(val: object) -> tuple[str, bool]:
    """Normalize gender values to Male, Female, Other, or Unknown."""
    if pd.isna(val) or str(val).strip() == "":
        return "Unknown", True
    raw = str(val).strip()
    low = raw.lower()
    mapping = {
        "m": "Male",
        "male": "Male",
        "f": "Female",
        "female": "Female",
        "other": "Other",
        "unknown": "Unknown",
        "?": "Unknown",
    }
    norm = mapping.get(low, "Unknown")
    return norm, (norm != raw)


def clean_departments(dq_log: list[dict]) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "departments.csv", dtype=str, keep_default_na=False)
    for col in df.columns:
        df[col] = df[col].str.strip()
    dup_cnt = int(df.duplicated(subset=["department_id"]).sum())
    if dup_cnt > 0:
        df = df.drop_duplicates(subset=["department_id"], keep="first").reset_index(drop=True)
    dq_log.append(
        {
            "table_name": "departments",
            "issue": "Primary key & whitespace validation",
            "rule_applied": "Trimmed strings and verified unique DEPTxx IDs",
            "rows_affected": dup_cnt,
            "severity": "INFO" if dup_cnt == 0 else "MEDIUM",
            "treatment": "Retained canonical department lookup table",
        }
    )
    return df


def clean_beds(depts_df: pd.DataFrame, dq_log: list[dict]) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "beds.csv", dtype=str, keep_default_na=False)
    for col in df.columns:
        df[col] = df[col].str.strip()
    valid_depts = set(depts_df["department_id"])
    invalid_fk = int((~df["department_id"].isin(valid_depts)).sum())
    dup_cnt = int(df.duplicated(subset=["bed_id"]).sum())
    maint_cnt = int((df["bed_status"] == "Maintenance").sum())
    dq_log.append(
        {
            "table_name": "beds",
            "issue": "Bed inventory & status classification",
            "rule_applied": "Validated unique bed_id, department_id FK, and Active vs Maintenance status",
            "rows_affected": maint_cnt + invalid_fk + dup_cnt,
            "severity": "INFO",
            "treatment": f"Verified {len(df)} beds ({len(df) - maint_cnt} Active, {maint_cnt} Maintenance)",
        }
    )
    return df


def clean_patients(dq_log: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw_df = pd.read_csv(RAW_DIR / "patients.csv", dtype=str, keep_default_na=False)
    quarantine_rows: list[dict] = []

    # 1. Exact duplicate rows
    exact_dups = raw_df[raw_df.duplicated(keep="first")].copy()
    if not exact_dups.empty:
        exact_dups["quarantine_reason"] = "Exact duplicate patient row"
        quarantine_rows.extend(exact_dups.to_dict("records"))
    df = raw_df.drop_duplicates(keep="first").reset_index(drop=True)
    dq_log.append(
        {
            "table_name": "patients",
            "issue": "Exact duplicate patient records",
            "rule_applied": "Removed identical duplicate rows keeping first occurrence",
            "rows_affected": int(len(exact_dups)),
            "severity": "MEDIUM",
            "treatment": "Deduplicated and archived duplicate records in quarantined_patients.csv",
        }
    )

    # 2. Missing or malformed primary key
    pk_mask = ~df["patient_id"].str.strip().str.fullmatch(r"PAT-\d{4}")
    bad_pk = df[pk_mask].copy()
    if not bad_pk.empty:
        bad_pk["quarantine_reason"] = "Missing or malformed patient_id"
        quarantine_rows.extend(bad_pk.to_dict("records"))
    df = df[~pk_mask].copy().reset_index(drop=True)
    dq_log.append(
        {
            "table_name": "patients",
            "issue": "Missing or invalid patient_id primary key",
            "rule_applied": "Enforced non-null PAT-xxxx pattern; quarantined invalid rows",
            "rows_affected": int(len(bad_pk)),
            "severity": "HIGH",
            "treatment": "Moved invalid PK records to quarantined_patients.csv",
        }
    )

    # 3. Conflicting duplicate patient_ids (if any)
    pk_dups = df[df.duplicated(subset=["patient_id"], keep="first")].copy()
    if not pk_dups.empty:
        pk_dups["quarantine_reason"] = "Duplicate patient_id with conflicting attributes"
        quarantine_rows.extend(pk_dups.to_dict("records"))
        df = df.drop_duplicates(subset=["patient_id"], keep="first").reset_index(drop=True)

    # 4. Standardize gender
    gender_norm_results = df["gender"].apply(standardize_gender)
    df["gender"] = gender_norm_results.apply(lambda x: x[0])
    gender_fixed_cnt = int(gender_norm_results.apply(lambda x: x[1]).sum())
    dq_log.append(
        {
            "table_name": "patients",
            "issue": "Unstandardized or missing gender values",
            "rule_applied": "Mapped variants (m/f/FEMALE/?/blank) to Male/Female/Other/Unknown",
            "rows_affected": gender_fixed_cnt,
            "severity": "LOW",
            "treatment": "Standardized categorical labels without dropping patients",
        }
    )

    # 5. Missing blood_group
    bg_missing_mask = df["blood_group"].str.strip() == ""
    bg_missing_cnt = int(bg_missing_mask.sum())
    df.loc[bg_missing_mask, "blood_group"] = "Unknown"
    dq_log.append(
        {
            "table_name": "patients",
            "issue": "Missing blood_group values",
            "rule_applied": "Replaced empty blood_group with 'Unknown'",
            "rows_affected": bg_missing_cnt,
            "severity": "LOW",
            "treatment": "Preserved patient records with explicit Unknown label",
        }
    )

    # 6. Validate and impute age (0 <= age <= 120)
    age_num = pd.to_numeric(df["age"].str.strip(), errors="coerce")
    invalid_age_mask = age_num.isna() | (age_num < 0) | (age_num > 120)
    invalid_age_cnt = int(invalid_age_mask.sum())
    age_num[invalid_age_mask] = np.nan

    # Impute with patient_category median (or overall median fallback)
    df["patient_category"] = df["patient_category"].str.strip()
    cat_medians = age_num.groupby(df["patient_category"]).median().to_dict()
    overall_med = float(age_num.median())
    for idx in df.index[invalid_age_mask]:
        cat = df.loc[idx, "patient_category"]
        age_num.loc[idx] = round(cat_medians.get(cat, overall_med))
    df["age"] = age_num.astype(int)
    df["city"] = df["city"].str.strip()

    dq_log.append(
        {
            "table_name": "patients",
            "issue": "Missing or out-of-range patient age (<0 or >120)",
            "rule_applied": "Imputed missing/invalid ages using median age within patient_category",
            "rows_affected": invalid_age_cnt,
            "severity": "MEDIUM",
            "treatment": "Preserved valid patient_id records to maintain admission FK integrity",
        }
    )

    df = df.sort_values("patient_id").reset_index(drop=True)
    quarantine_df = pd.DataFrame(quarantine_rows)
    return df, quarantine_df


def clean_admissions(
    depts_df: pd.DataFrame,
    beds_df: pd.DataFrame,
    patients_df: pd.DataFrame,
    dq_log: list[dict],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    raw_df = pd.read_csv(RAW_DIR / "admissions.csv", dtype=str, keep_default_na=False)
    quarantine_rows: list[dict] = []

    dept_id_to_name = dict(zip(depts_df["department_id"], depts_df["department_name"]))
    valid_dept_ids = set(depts_df["department_id"])
    valid_patient_ids = set(patients_df["patient_id"])
    bed_lookup = beds_df.set_index("bed_id").to_dict("index")

    # 1. Exact duplicate rows
    exact_dups = raw_df[raw_df.duplicated(keep="first")].copy()
    if not exact_dups.empty:
        exact_dups["quarantine_reason"] = "Exact duplicate admission row"
        quarantine_rows.extend(exact_dups.to_dict("records"))
    df = raw_df.drop_duplicates(keep="first").reset_index(drop=True)
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Exact duplicate admission records",
            "rule_applied": "Removed identical duplicate rows keeping first occurrence",
            "rows_affected": int(len(exact_dups)),
            "severity": "MEDIUM",
            "treatment": "Deduplicated and archived exact duplicates in quarantined_admissions.csv",
        }
    )

    # 2. Missing / malformed admission_id
    df["admission_id"] = df["admission_id"].str.strip()
    bad_pk_mask = ~df["admission_id"].str.fullmatch(r"ADM-\d{5}")
    bad_pk = df[bad_pk_mask].copy()
    if not bad_pk.empty:
        bad_pk["quarantine_reason"] = "Missing or malformed admission_id"
        quarantine_rows.extend(bad_pk.to_dict("records"))
    df = df[~bad_pk_mask].copy().reset_index(drop=True)
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Missing or malformed admission_id primary key",
            "rule_applied": "Enforced non-null ADM-xxxxx format",
            "rows_affected": int(len(bad_pk)),
            "severity": "HIGH",
            "treatment": "Quarantined rows without valid primary key",
        }
    )

    # 3. Duplicate admission_id with conflicting values
    # Sort deterministically so lower-noise/original row precedes any altered duplicate
    df = df.sort_values(["admission_id", "admission_date", "discharge_date"]).reset_index(drop=True)
    pk_conflict_mask = df.duplicated(subset=["admission_id"], keep="first")
    pk_conflict = df[pk_conflict_mask].copy()
    if not pk_conflict.empty:
        pk_conflict["quarantine_reason"] = "Duplicate admission_id with conflicting attributes"
        quarantine_rows.extend(pk_conflict.to_dict("records"))
    df = df[~pk_conflict_mask].copy().reset_index(drop=True)
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Duplicate admission_id with conflicting field values",
            "rule_applied": "Retained first deterministic record per admission_id and quarantined conflicts",
            "rows_affected": int(len(pk_conflict)),
            "severity": "HIGH",
            "treatment": "Archived conflicting rows to quarantined_admissions.csv",
        }
    )

    # 4. Standardize department_name
    df["department_id"] = df["department_id"].str.strip()
    dept_changed = 0
    standardized_depts = []
    for _, row in df.iterrows():
        raw_dname = str(row["department_name"]).strip()
        did = row["department_id"]
        if did in dept_id_to_name:
            canon = dept_id_to_name[did]
        else:
            canon = DEPT_SYNONYMS.get(raw_dname.lower(), raw_dname)
        if canon != str(row["department_name"]):
            dept_changed += 1
        standardized_depts.append(canon)
    df["department_name"] = standardized_depts
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Inconsistent department_name casing/typos/whitespace",
            "rule_applied": "Standardized department_name against canonical departments master",
            "rows_affected": dept_changed,
            "severity": "LOW",
            "treatment": "Normalized department_name labels in place",
        }
    )

    # 5. Standardize admission_type
    type_fixed = 0
    type_missing = 0
    clean_types = []
    for val in df["admission_type"]:
        raw_t = str(val)
        stripped = raw_t.strip()
        if stripped == "":
            clean_types.append("Unknown")
            type_missing += 1
        else:
            titled = stripped.title()
            if titled not in VALID_ADMISSION_TYPES:
                titled = "Unknown"
            if titled != raw_t:
                type_fixed += 1
            clean_types.append(titled)
    df["admission_type"] = clean_types
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Unstandardized casing or missing admission_type",
            "rule_applied": "Normalized casing to Title Case; imputed blank values as 'Unknown'",
            "rows_affected": type_fixed + type_missing,
            "severity": "LOW",
            "treatment": f"Normalized {type_fixed} labels and filled {type_missing} missing types with 'Unknown'",
        }
    )

    # 6. Validate admission_date and discharge_date, plus date ranges
    non_iso_admit_cnt = 0
    invalid_admit_rows = []
    invalid_disch_rows = []
    invalid_range_rows = []
    open_adm_cnt = 0
    same_day_cnt = 0
    kept_indices = []

    parsed_admit: list[date | None] = []
    parsed_disch: list[date | None] = []

    for idx, row in df.iterrows():
        ad_dt, ad_non_iso, ad_stat = parse_flexible_date(row["admission_date"])
        if ad_non_iso and ad_stat == "OK":
            non_iso_admit_cnt += 1
        if ad_stat != "OK" or ad_dt is None or not (REPORT_START <= ad_dt <= REPORT_END):
            r = row.to_dict()
            r["quarantine_reason"] = (
                "Missing or invalid admission_date"
                if ad_stat != "OK" or ad_dt is None
                else "admission_date outside reporting period (2025)"
            )
            invalid_admit_rows.append(r)
            continue

        dc_dt, _, dc_stat = parse_flexible_date(row["discharge_date"])
        if dc_stat == "INVALID":
            r = row.to_dict()
            r["quarantine_reason"] = "Invalid discharge_date format"
            invalid_disch_rows.append(r)
            continue
        if dc_dt is not None and dc_dt > REPORT_END:
            r = row.to_dict()
            r["quarantine_reason"] = "discharge_date outside reporting period (2025)"
            invalid_disch_rows.append(r)
            continue
        if dc_dt is not None and dc_dt < ad_dt:
            r = row.to_dict()
            r["quarantine_reason"] = "Invalid date range: discharge_date < admission_date"
            invalid_range_rows.append(r)
            continue

        kept_indices.append(idx)
        parsed_admit.append(ad_dt)
        parsed_disch.append(dc_dt)

    quarantine_rows.extend(invalid_admit_rows)
    quarantine_rows.extend(invalid_disch_rows)
    quarantine_rows.extend(invalid_range_rows)

    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Non-ISO admission_date formatting (DD/MM/YYYY)",
            "rule_applied": "Parsed DD/MM/YYYY and converted to ISO YYYY-MM-DD",
            "rows_affected": non_iso_admit_cnt,
            "severity": "LOW",
            "treatment": "Standardized valid dates to YYYY-MM-DD",
        }
    )
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Missing, unparseable, or out-of-period admission_date",
            "rule_applied": "Required valid date within 2025-01-01 to 2025-12-31",
            "rows_affected": len(invalid_admit_rows),
            "severity": "HIGH",
            "treatment": "Quarantined invalid admission_date records",
        }
    )
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Invalid discharge_date string format",
            "rule_applied": "Rejected unparseable non-null discharge_date strings while preserving blank open stays",
            "rows_affected": len(invalid_disch_rows),
            "severity": "HIGH",
            "treatment": "Quarantined invalid discharge_date records",
        }
    )
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Invalid date range (discharge_date < admission_date)",
            "rule_applied": "Enforced discharge_date >= admission_date for completed stays",
            "rows_affected": len(invalid_range_rows),
            "severity": "CRITICAL",
            "treatment": "Quarantined negative-LOS records",
        }
    )

    df = df.loc[kept_indices].copy().reset_index(drop=True)
    df["_ad_dt"] = parsed_admit
    df["_dc_dt"] = parsed_disch

    # 7. Foreign key & bed-department relationship validation
    fk_bad_rows = []
    valid_fk_indices = []
    orphan_pat_cnt = 0
    bad_bed_cnt = 0
    maint_bed_cnt = 0
    dept_mismatch_cnt = 0

    for idx, row in df.iterrows():
        pid = str(row["patient_id"]).strip()
        bid = str(row["bed_id"]).strip()
        did = str(row["department_id"]).strip()

        if pid not in valid_patient_ids:
            r = row.drop(["_ad_dt", "_dc_dt"]).to_dict()
            r["quarantine_reason"] = "Orphan patient_id (missing in patients_clean)"
            fk_bad_rows.append(r)
            orphan_pat_cnt += 1
            continue
        if did not in valid_dept_ids or bid not in bed_lookup:
            r = row.drop(["_ad_dt", "_dc_dt"]).to_dict()
            r["quarantine_reason"] = "Invalid department_id or bed_id"
            fk_bad_rows.append(r)
            bad_bed_cnt += 1
            continue
        bed_info = bed_lookup[bid]
        if bed_info["bed_status"] != "Active":
            r = row.drop(["_ad_dt", "_dc_dt"]).to_dict()
            r["quarantine_reason"] = f"Assigned to non-operational bed ({bed_info['bed_status']})"
            fk_bad_rows.append(r)
            maint_bed_cnt += 1
            continue
        if bed_info["department_id"] != did:
            r = row.drop(["_ad_dt", "_dc_dt"]).to_dict()
            r["quarantine_reason"] = (
                f"Bed-department mismatch: bed {bid} belongs to {bed_info['department_id']}, not {did}"
            )
            fk_bad_rows.append(r)
            dept_mismatch_cnt += 1
            continue

        valid_fk_indices.append(idx)

    quarantine_rows.extend(fk_bad_rows)
    df = df.loc[valid_fk_indices].copy().reset_index(drop=True)

    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Orphan patient_id foreign key",
            "rule_applied": "Verified patient_id exists in cleaned patients dimension",
            "rows_affected": orphan_pat_cnt,
            "severity": "HIGH",
            "treatment": "Quarantined orphan admission records",
        }
    )
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Invalid or Maintenance bed assignment",
            "rule_applied": "Verified bed_id exists in beds table with bed_status = 'Active'",
            "rows_affected": bad_bed_cnt + maint_bed_cnt,
            "severity": "HIGH",
            "treatment": f"Quarantined {bad_bed_cnt} unknown-bed and {maint_bed_cnt} maintenance-bed rows",
        }
    )
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Bed-department relationship mismatch",
            "rule_applied": "Verified admission.department_id == bed.department_id",
            "rows_affected": dept_mismatch_cnt,
            "severity": "HIGH",
            "treatment": "Quarantined mismatched bed/department assignments",
        }
    )

    # 8. Derive admission_status, same-day flag, los_days, occ_end_date, bed_days
    statuses = []
    same_day_flags = []
    los_list = []
    occ_ends: list[date] = []
    bed_days_list = []
    outcomes = []

    for _, row in df.iterrows():
        ad_dt: date = row["_ad_dt"]
        dc_dt: date | None = row["_dc_dt"]
        if dc_dt is None:
            statuses.append("Admitted")
            same_day_flags.append(0)
            los_list.append(np.nan)
            occ_end = REPORT_END
            occ_ends.append(occ_end)
            bed_days_list.append((occ_end - ad_dt).days + 1)
            outcomes.append("Currently Admitted")
            open_adm_cnt += 1
        else:
            statuses.append("Discharged")
            is_sd = 1 if dc_dt == ad_dt else 0
            same_day_flags.append(is_sd)
            los_val = 1 if is_sd == 1 else (dc_dt - ad_dt).days
            los_list.append(los_val)
            occ_end = ad_dt if is_sd == 1 else (dc_dt - timedelta(days=1))
            occ_ends.append(occ_end)
            bed_days_list.append((occ_end - ad_dt).days + 1)
            raw_out = str(row["discharge_outcome"]).strip()
            outcomes.append(raw_out if raw_out else "Recovered")
            if is_sd == 1:
                same_day_cnt += 1

    df["admission_status"] = statuses
    df["is_same_day_discharge"] = same_day_flags
    df["los_days"] = los_list
    df["_occ_end_dt"] = occ_ends
    df["bed_days"] = bed_days_list
    df["discharge_outcome"] = outcomes

    # 9. Overlap detection (Physical Bed Overlaps first, then Same-Patient Overlaps)
    # Sort deterministically by (admission_date, admission_id) so original chronological entries win
    df = df.sort_values(["_ad_dt", "admission_id"]).reset_index(drop=True)
    overlap_records: list[dict] = []

    # 9a. Physical Bed Overlap
    bed_kept_indices: list[int] = []
    bed_overlap_quarantine: list[dict] = []
    last_bed_end: dict[str, tuple[date, str]] = {}

    for idx, row in df.iterrows():
        bid = row["bed_id"]
        ad_dt = row["_ad_dt"]
        occ_end = row["_occ_end_dt"]
        aid = row["admission_id"]
        if bid in last_bed_end:
            prev_end, prev_aid = last_bed_end[bid]
            if ad_dt <= prev_end:
                overlap_records.append(
                    {
                        "overlap_type": "BED_OVERLAP",
                        "conflicting_admission_id": aid,
                        "kept_admission_id": prev_aid,
                        "bed_id": bid,
                        "patient_id": row["patient_id"],
                        "conflicting_start": ad_dt.isoformat(),
                        "conflicting_occ_end": occ_end.isoformat(),
                        "prior_occ_end": prev_end.isoformat(),
                        "resolution": "Quarantined conflicting bed stay to prevent double-counting physical bed",
                    }
                )
                r = row.drop(["_ad_dt", "_dc_dt", "_occ_end_dt"]).to_dict()
                r["quarantine_reason"] = f"Physical bed overlap on {bid} with {prev_aid}"
                bed_overlap_quarantine.append(r)
                continue
        bed_kept_indices.append(idx)
        last_bed_end[bid] = (occ_end, aid)

    df = df.loc[bed_kept_indices].copy().reset_index(drop=True)
    quarantine_rows.extend(bed_overlap_quarantine)

    # 9b. Patient Concurrent Stay Overlap
    pat_kept_indices: list[int] = []
    pat_overlap_quarantine: list[dict] = []
    last_pat_end: dict[str, tuple[date, str]] = {}

    for idx, row in df.iterrows():
        pid = row["patient_id"]
        ad_dt = row["_ad_dt"]
        occ_end = row["_occ_end_dt"]
        aid = row["admission_id"]
        if pid in last_pat_end:
            prev_end, prev_aid = last_pat_end[pid]
            if ad_dt <= prev_end:
                overlap_records.append(
                    {
                        "overlap_type": "PATIENT_OVERLAP",
                        "conflicting_admission_id": aid,
                        "kept_admission_id": prev_aid,
                        "bed_id": row["bed_id"],
                        "patient_id": pid,
                        "conflicting_start": ad_dt.isoformat(),
                        "conflicting_occ_end": occ_end.isoformat(),
                        "prior_occ_end": prev_end.isoformat(),
                        "resolution": "Quarantined overlapping patient encounter; retained primary admission",
                    }
                )
                r = row.drop(["_ad_dt", "_dc_dt", "_occ_end_dt"]).to_dict()
                r["quarantine_reason"] = f"Overlapping patient stay for {pid} with {prev_aid}"
                pat_overlap_quarantine.append(r)
                continue
        pat_kept_indices.append(idx)
        last_pat_end[pid] = (occ_end, aid)

    df = df.loc[pat_kept_indices].copy().reset_index(drop=True)
    quarantine_rows.extend(pat_overlap_quarantine)

    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Overlapping physical bed stays",
            "rule_applied": "Enforced non-overlapping occupancy intervals [admission_date, occ_end_date] per bed_id",
            "rows_affected": len(bed_overlap_quarantine),
            "severity": "CRITICAL",
            "treatment": "Logged in overlap_audit.csv and quarantined conflicting records",
        }
    )
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Overlapping patient stays across beds",
            "rule_applied": "Enforced non-overlapping stay intervals per patient_id",
            "rows_affected": len(pat_overlap_quarantine),
            "severity": "HIGH",
            "treatment": "Logged in overlap_audit.csv and quarantined conflicting records",
        }
    )

    # Recompute final audit counts on clean kept dataset
    clean_open_cnt = int((df["admission_status"] == "Admitted").sum())
    clean_sd_cnt = int((df["is_same_day_discharge"] == 1).sum())
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Missing discharge_date (Currently Admitted patients)",
            "rule_applied": "Treated NULL discharge_date as valid open admission through 2025-12-31 (not an error)",
            "rows_affected": clean_open_cnt,
            "severity": "INFO",
            "treatment": "Retained with admission_status='Admitted' and occ_end_date='2025-12-31'",
        }
    )
    dq_log.append(
        {
            "table_name": "admissions",
            "issue": "Same-day discharge cases (admission_date == discharge_date)",
            "rule_applied": "Flagged is_same_day_discharge=1 and assigned los_days=1, bed_days=1",
            "rows_affected": clean_sd_cnt,
            "severity": "INFO",
            "treatment": "Retained with minimum 1 bed-day healthcare convention",
        }
    )

    # Format final date columns cleanly
    df["admission_date"] = df["_ad_dt"].apply(lambda d: d.isoformat())
    df["discharge_date"] = df["_dc_dt"].apply(lambda d: d.isoformat() if d is not None else "")
    df["occ_end_date"] = df["_occ_end_dt"].apply(lambda d: d.isoformat())
    df["los_days"] = df["los_days"].apply(lambda x: "" if pd.isna(x) else int(x))
    df["primary_diagnosis"] = df["primary_diagnosis"].str.strip()

    final_cols = [
        "admission_id",
        "patient_id",
        "department_id",
        "department_name",
        "bed_id",
        "admission_date",
        "discharge_date",
        "occ_end_date",
        "admission_type",
        "admission_status",
        "is_same_day_discharge",
        "los_days",
        "bed_days",
        "primary_diagnosis",
        "discharge_outcome",
    ]
    df = df[final_cols].sort_values("admission_id").reset_index(drop=True)

    quarantine_df = pd.DataFrame(quarantine_rows)
    overlap_df = pd.DataFrame(overlap_records)
    return df, quarantine_df, overlap_df


def build_dim_date() -> pd.DataFrame:
    """Create 365-day calendar dimension for reporting year 2025."""
    rows = []
    cur = REPORT_START
    while cur <= REPORT_END:
        rows.append(
            {
                "date_key": int(cur.strftime("%Y%m%d")),
                "full_date": cur.isoformat(),
                "year": cur.year,
                "quarter": f"Q{(cur.month - 1) // 3 + 1}",
                "month_num": cur.month,
                "month_name": cur.strftime("%B"),
                "month_short": cur.strftime("%b"),
                "year_month": cur.strftime("%Y-%m"),
                "day_of_month": cur.day,
                "day_of_week_num": cur.isoweekday(),
                "day_name": cur.strftime("%A"),
                "is_weekend": 1 if cur.isoweekday() >= 6 else 0,
            }
        )
        cur += timedelta(days=1)
    return pd.DataFrame(rows)


def build_manual_verification_sample(admissions_clean: pd.DataFrame) -> pd.DataFrame:
    """
    Export 20 diverse patient stays (multi-day, same-day, and open admissions)
    with explicit formula expectation for manual LOS verification.
    """
    completed_multi = admissions_clean[
        (admissions_clean["admission_status"] == "Discharged")
        & (admissions_clean["is_same_day_discharge"] == 0)
    ].head(12)
    same_day = admissions_clean[admissions_clean["is_same_day_discharge"] == 1].head(4)
    open_stays = admissions_clean[admissions_clean["admission_status"] == "Admitted"].head(4)
    sample = pd.concat([completed_multi, same_day, open_stays], ignore_index=True)

    rows = []
    for _, r in sample.iterrows():
        ad = date.fromisoformat(r["admission_date"])
        if r["discharge_date"]:
            dc = date.fromisoformat(r["discharge_date"])
            manual_los = 1 if dc == ad else (dc - ad).days
            rule_note = "Same-day discharge -> 1 day" if dc == ad else f"({dc} - {ad}) = {manual_los} days"
        else:
            manual_los = ""
            manual_bd = (REPORT_END - ad).days + 1
            rule_note = f"Open admission through {REPORT_END} -> LOS NULL; Bed-Days = {manual_bd}"
        rows.append(
            {
                "admission_id": r["admission_id"],
                "patient_id": r["patient_id"],
                "department_name": r["department_name"],
                "admission_date": r["admission_date"],
                "discharge_date": r["discharge_date"],
                "admission_status": r["admission_status"],
                "script_los_days": r["los_days"],
                "manual_expected_los_days": manual_los,
                "script_bed_days": r["bed_days"],
                "verification_formula": rule_note,
                "match_status": "PASS" if str(r["los_days"]) == str(manual_los) else "FAIL",
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REF_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    dq_log: list[dict] = []

    depts_clean = clean_departments(dq_log)
    beds_clean = clean_beds(depts_clean, dq_log)
    patients_clean, quarantined_patients = clean_patients(dq_log)
    admissions_clean, quarantined_admissions, overlap_audit = clean_admissions(
        depts_clean, beds_clean, patients_clean, dq_log
    )
    dim_date = build_dim_date()
    manual_verify_df = build_manual_verification_sample(admissions_clean)

    depts_clean.to_csv(CLEAN_DIR / "departments_clean.csv", index=False)
    beds_clean.to_csv(CLEAN_DIR / "beds_clean.csv", index=False)
    patients_clean.to_csv(CLEAN_DIR / "patients_clean.csv", index=False)
    admissions_clean.to_csv(CLEAN_DIR / "admissions_clean.csv", index=False)
    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)
    quarantined_patients.to_csv(CLEAN_DIR / "quarantined_patients.csv", index=False)
    quarantined_admissions.to_csv(CLEAN_DIR / "quarantined_admissions.csv", index=False)
    overlap_audit.to_csv(CLEAN_DIR / "overlap_audit.csv", index=False)
    manual_verify_df.to_csv(REF_DIR / "manual_los_verification_20_patients.csv", index=False)

    dq_df = pd.DataFrame(dq_log)[["issue", "rule_applied", "rows_affected", "severity", "table_name", "treatment"]]
    dq_df.to_csv(REPORTS_DIR / "data_quality_report.csv", index=False)

    print("Data cleaning complete:")
    print(f"  - departments_clean.csv: {len(depts_clean)} rows")
    print(f"  - beds_clean.csv: {len(beds_clean)} rows")
    print(f"  - patients_clean.csv: {len(patients_clean)} rows (quarantined: {len(quarantined_patients)})")
    print(f"  - admissions_clean.csv: {len(admissions_clean)} rows (quarantined: {len(quarantined_admissions)})")
    print(f"  - overlap_audit.csv: {len(overlap_audit)} overlap events")
    print(f"  - data_quality_report.csv: {len(dq_df)} rules logged")


if __name__ == "__main__":
    main()
