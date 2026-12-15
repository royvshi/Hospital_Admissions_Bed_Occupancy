"""
03_load_oracle.py
-----------------
Stage P8: Database Loader and Analytical Query Runner.

Primary Mode (Oracle Database):
    Reads credentials strictly from environment variables (or .env):
        ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN
    Executes sql/schema.sql, loads all cleaned CSV tables from data/clean/,
    creates reporting views from sql/views.sql, runs all 7 queries in
    sql/queries.sql, and saves outputs to reports/sql_results/.

Verification Mode (SQLite Local Mirror):
    When no Oracle Database instance is configured locally (--engine auto or
    --engine sqlite), runs the clearly separated SQLite verification mirror
    (sql/sqlite_mirror.sql) against data/reference/hospital_verification.db
    so all 7 queries and Python-vs-SQL reconciliations remain 100% verifiable.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REF_DIR = PROJECT_ROOT / "data" / "reference"
SQL_DIR = PROJECT_ROOT / "sql"
RESULTS_DIR = PROJECT_ROOT / "reports" / "sql_results"

QUERY_OUTPUT_NAMES = [
    "q1_total_admissions.csv",
    "q2_average_length_of_stay.csv",
    "q3_department_bed_occupancy.csv",
    "q4_monthly_admissions_discharges.csv",
    "q5_daily_occupancy_peak_load.csv",
    "q6_current_patients_bed_availability.csv",
    "q7_mom_changes_lag.csv",
]

# SQLite mirror translations matching sql/queries.sql 1-for-1
SQLITE_MIRROR_QUERIES: list[tuple[str, str]] = [
    (
        "q1_total_admissions.csv",
        """
        SELECT
            COUNT(*) AS total_admissions,
            SUM(CASE WHEN admission_status = 'Discharged' THEN 1 ELSE 0 END) AS total_discharges,
            SUM(CASE WHEN admission_status = 'Admitted' THEN 1 ELSE 0 END) AS currently_admitted,
            SUM(CASE WHEN is_same_day_discharge = 1 THEN 1 ELSE 0 END) AS same_day_discharges,
            SUM(CASE WHEN admission_type = 'Emergency' THEN 1 ELSE 0 END) AS emergency_admissions,
            SUM(CASE WHEN admission_type = 'Elective' THEN 1 ELSE 0 END) AS elective_admissions,
            SUM(CASE WHEN admission_type = 'Urgent' THEN 1 ELSE 0 END) AS urgent_admissions,
            SUM(CASE WHEN admission_type = 'Referral' THEN 1 ELSE 0 END) AS referral_admissions,
            SUM(bed_days) AS total_occupied_bed_days
        FROM fact_admissions
        """,
    ),
    (
        "q2_average_length_of_stay.csv",
        """
        SELECT * FROM (
            SELECT
                d.department_name AS department_name,
                COUNT(CASE WHEN f.discharge_date IS NOT NULL THEN 1 END) AS completed_admissions,
                SUM(CASE WHEN f.is_same_day_discharge = 1 THEN 1 ELSE 0 END) AS same_day_discharges,
                ROUND(
                    AVG(
                        CASE
                            WHEN f.discharge_date IS NULL THEN NULL
                            WHEN f.discharge_date = f.admission_date THEN 1.0
                            ELSE (julianday(f.discharge_date) - julianday(f.admission_date))
                        END
                    ),
                    2
                ) AS avg_length_of_stay_days,
                CAST(MIN(
                    CASE
                        WHEN f.discharge_date IS NULL THEN NULL
                        WHEN f.discharge_date = f.admission_date THEN 1
                        ELSE CAST(julianday(f.discharge_date) - julianday(f.admission_date) AS INTEGER)
                    END
                ) AS INTEGER) AS min_los_days,
                CAST(MAX(
                    CASE
                        WHEN f.discharge_date IS NULL THEN NULL
                        WHEN f.discharge_date = f.admission_date THEN 1
                        ELSE CAST(julianday(f.discharge_date) - julianday(f.admission_date) AS INTEGER)
                    END
                ) AS INTEGER) AS max_los_days
            FROM fact_admissions f
            JOIN dim_departments d ON f.department_id = d.department_id
            GROUP BY d.department_name
            UNION ALL
            SELECT
                'ALL DEPARTMENTS' AS department_name,
                COUNT(CASE WHEN f.discharge_date IS NOT NULL THEN 1 END),
                SUM(CASE WHEN f.is_same_day_discharge = 1 THEN 1 ELSE 0 END),
                ROUND(
                    AVG(
                        CASE
                            WHEN f.discharge_date IS NULL THEN NULL
                            WHEN f.discharge_date = f.admission_date THEN 1.0
                            ELSE (julianday(f.discharge_date) - julianday(f.admission_date))
                        END
                    ),
                    2
                ),
                CAST(MIN(
                    CASE
                        WHEN f.discharge_date IS NULL THEN NULL
                        WHEN f.discharge_date = f.admission_date THEN 1
                        ELSE CAST(julianday(f.discharge_date) - julianday(f.admission_date) AS INTEGER)
                    END
                ) AS INTEGER),
                CAST(MAX(
                    CASE
                        WHEN f.discharge_date IS NULL THEN NULL
                        WHEN f.discharge_date = f.admission_date THEN 1
                        ELSE CAST(julianday(f.discharge_date) - julianday(f.admission_date) AS INTEGER)
                    END
                ) AS INTEGER)
            FROM fact_admissions f
        ) t
        ORDER BY
            CASE WHEN department_name = 'ALL DEPARTMENTS' THEN 1 ELSE 0 END,
            avg_length_of_stay_days DESC
        """,
    ),
    (
        "q3_department_bed_occupancy.csv",
        """
        WITH dept_capacity AS (
            SELECT
                d.department_id,
                d.department_name,
                COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) AS operational_beds,
                COUNT(CASE WHEN b.bed_status = 'Maintenance' THEN 1 END) AS maintenance_beds,
                COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) * 365 AS available_bed_days
            FROM dim_departments d
            JOIN dim_beds b ON d.department_id = b.department_id
            GROUP BY d.department_id, d.department_name
        ),
        dept_usage AS (
            SELECT
                department_id,
                COUNT(*) AS total_admissions,
                CAST(SUM(
                    CASE
                        WHEN discharge_date IS NULL THEN (julianday('2025-12-31') - julianday(admission_date)) + 1
                        WHEN discharge_date = admission_date THEN 1
                        ELSE (julianday(discharge_date) - julianday(admission_date))
                    END
                ) AS INTEGER) AS occupied_bed_days
            FROM fact_admissions
            GROUP BY department_id
        )
        SELECT
            c.department_id,
            c.department_name,
            c.operational_beds,
            c.maintenance_beds,
            u.total_admissions,
            u.occupied_bed_days,
            c.available_bed_days,
            ROUND((u.occupied_bed_days * 100.0) / NULLIF(c.available_bed_days, 0), 2) AS bed_occupancy_rate_pct
        FROM dept_capacity c
        JOIN dept_usage u ON c.department_id = u.department_id
        ORDER BY bed_occupancy_rate_pct DESC
        """,
    ),
    (
        "q4_monthly_admissions_discharges.csv",
        """
        WITH monthly_admits AS (
            SELECT substr(admission_date, 1, 7) AS year_month, COUNT(*) AS monthly_admissions
            FROM fact_admissions
            GROUP BY substr(admission_date, 1, 7)
        ),
        monthly_discharges AS (
            SELECT substr(discharge_date, 1, 7) AS year_month, COUNT(*) AS monthly_discharges
            FROM fact_admissions
            WHERE discharge_date IS NOT NULL
            GROUP BY substr(discharge_date, 1, 7)
        ),
        monthly_bed_days AS (
            SELECT
                dt.year_month,
                dt.month_num,
                dt.month_name,
                COUNT(DISTINCT dt.full_date) AS days_in_month,
                COUNT(f.admission_id) AS occupied_bed_days
            FROM dim_date dt
            LEFT JOIN fact_admissions f
                ON dt.full_date BETWEEN f.admission_date AND f.occ_end_date
            GROUP BY dt.year_month, dt.month_num, dt.month_name
        ),
        active_cap AS (
            SELECT COUNT(*) AS operational_beds FROM dim_beds WHERE bed_status = 'Active'
        )
        SELECT
            mb.year_month,
            mb.month_name,
            mb.days_in_month,
            COALESCE(ma.monthly_admissions, 0) AS monthly_admissions,
            COALESCE(md.monthly_discharges, 0) AS monthly_discharges,
            COALESCE(ma.monthly_admissions, 0) - COALESCE(md.monthly_discharges, 0) AS net_patient_flow,
            mb.occupied_bed_days,
            mb.days_in_month * ac.operational_beds AS available_bed_days,
            ROUND((mb.occupied_bed_days * 100.0) / NULLIF(mb.days_in_month * ac.operational_beds, 0), 2) AS monthly_bor_pct
        FROM monthly_bed_days mb
        CROSS JOIN active_cap ac
        LEFT JOIN monthly_admits ma ON mb.year_month = ma.year_month
        LEFT JOIN monthly_discharges md ON mb.year_month = md.year_month
        ORDER BY mb.month_num
        """,
    ),
    (
        "q5_daily_occupancy_peak_load.csv",
        """
        WITH active_cap AS (
            SELECT COUNT(*) AS operational_beds FROM dim_beds WHERE bed_status = 'Active'
        ),
        daily_occ AS (
            SELECT
                dt.full_date AS calendar_date,
                dt.year_month,
                dt.day_name,
                COUNT(DISTINCT f.bed_id) AS occupied_beds
            FROM dim_date dt
            LEFT JOIN fact_admissions f
                ON dt.full_date BETWEEN f.admission_date AND f.occ_end_date
            GROUP BY dt.full_date, dt.year_month, dt.day_name
        )
        SELECT
            d.calendar_date,
            d.year_month,
            d.day_name,
            d.occupied_beds,
            ac.operational_beds - d.occupied_beds AS available_beds,
            ac.operational_beds,
            ROUND((d.occupied_beds * 100.0) / ac.operational_beds, 2) AS daily_bor_pct,
            CASE
                WHEN (d.occupied_beds * 100.0) / ac.operational_beds >= 85 THEN 'Peak Load (>=85%)'
                WHEN (d.occupied_beds * 100.0) / ac.operational_beds >= 75 THEN 'High Load (75-84.9%)'
                ELSE 'Normal (<75%)'
            END AS load_category
        FROM daily_occ d
        CROSS JOIN active_cap ac
        ORDER BY d.occupied_beds DESC, d.calendar_date ASC
        """,
    ),
    (
        "q6_current_patients_bed_availability.csv",
        """
        WITH dept_beds AS (
            SELECT
                d.department_id,
                d.department_name,
                COUNT(*) AS total_physical_beds,
                COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) AS operational_beds,
                COUNT(CASE WHEN b.bed_status = 'Maintenance' THEN 1 END) AS maintenance_beds
            FROM dim_departments d
            JOIN dim_beds b ON d.department_id = b.department_id
            GROUP BY d.department_id, d.department_name
        ),
        open_stays AS (
            SELECT
                department_id,
                COUNT(*) AS currently_admitted_patients,
                COUNT(DISTINCT bed_id) AS occupied_beds
            FROM fact_admissions
            WHERE admission_status = 'Admitted'
            GROUP BY department_id
        )
        SELECT
            db.department_id,
            db.department_name,
            db.total_physical_beds,
            db.operational_beds,
            db.maintenance_beds,
            COALESCE(os.currently_admitted_patients, 0) AS currently_admitted_patients,
            COALESCE(os.occupied_beds, 0) AS occupied_beds,
            db.operational_beds - COALESCE(os.occupied_beds, 0) AS available_beds,
            ROUND((COALESCE(os.occupied_beds, 0) * 100.0) / NULLIF(db.operational_beds, 0), 2) AS snapshot_occupancy_pct
        FROM dept_beds db
        LEFT JOIN open_stays os ON db.department_id = os.department_id
        ORDER BY snapshot_occupancy_pct DESC
        """,
    ),
    (
        "q7_mom_changes_lag.csv",
        """
        WITH monthly_metrics AS (
            SELECT
                dt.year_month,
                dt.month_num,
                dt.month_name,
                COUNT(DISTINCT CASE WHEN f.admit_date_key = dt.date_key THEN f.admission_id END) AS total_admissions,
                COUNT(f.admission_id) AS occupied_bed_days,
                COUNT(DISTINCT dt.full_date) * (SELECT COUNT(*) FROM dim_beds WHERE bed_status = 'Active') AS available_bed_days
            FROM dim_date dt
            LEFT JOIN fact_admissions f
                ON dt.full_date BETWEEN f.admission_date AND f.occ_end_date
            GROUP BY dt.year_month, dt.month_num, dt.month_name
        ),
        monthly_bor AS (
            SELECT
                year_month,
                month_num,
                month_name,
                total_admissions,
                occupied_bed_days,
                ROUND((occupied_bed_days * 100.0) / NULLIF(available_bed_days, 0), 2) AS monthly_bor_pct
            FROM monthly_metrics
        )
        SELECT
            year_month,
            month_name,
            total_admissions,
            LAG(total_admissions) OVER (ORDER BY month_num) AS prev_month_admissions,
            total_admissions - LAG(total_admissions) OVER (ORDER BY month_num) AS mom_admission_diff,
            ROUND(
                ((total_admissions - LAG(total_admissions) OVER (ORDER BY month_num)) * 100.0)
                / NULLIF(LAG(total_admissions) OVER (ORDER BY month_num), 0),
                2
            ) AS mom_admission_pct_change,
            monthly_bor_pct,
            LAG(monthly_bor_pct) OVER (ORDER BY month_num) AS prev_month_bor_pct,
            ROUND(monthly_bor_pct - LAG(monthly_bor_pct) OVER (ORDER BY month_num), 2) AS mom_bor_point_change
        FROM monthly_bor
        ORDER BY month_num
        """,
    ),
]


def load_env_file() -> None:
    """Load optional .env file from project root without overriding existing env vars."""
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def prepare_fact_dataframe() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read cleaned CSVs and enrich fact_admissions with date keys for star schema loading."""
    depts = pd.read_csv(CLEAN_DIR / "departments_clean.csv")
    beds = pd.read_csv(CLEAN_DIR / "beds_clean.csv")
    patients = pd.read_csv(CLEAN_DIR / "patients_clean.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    adm = pd.read_csv(CLEAN_DIR / "admissions_clean.csv", dtype={"discharge_date": str})

    adm["admit_date_key"] = adm["admission_date"].str.replace("-", "", regex=False).astype(int)
    adm["discharge_date_key"] = adm["discharge_date"].apply(
        lambda x: int(x.replace("-", "")) if pd.notna(x) and str(x).strip() != "" else None
    )
    adm["discharge_date"] = adm["discharge_date"].apply(
        lambda x: x if pd.notna(x) and str(x).strip() != "" else None
    )
    adm["los_days"] = pd.to_numeric(adm["los_days"], errors="coerce")

    fact = adm[
        [
            "admission_id",
            "patient_id",
            "department_id",
            "bed_id",
            "admit_date_key",
            "discharge_date_key",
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
    ].copy()
    return depts, beds, patients, dim_date, fact


def split_oracle_ddl_statements(ddl_text: str) -> list[str]:
    """Split Oracle SQL*Plus DDL file into PL/SQL blocks and semicolon SQL statements."""
    statements: list[str] = []
    # Extract PL/SQL block ending with '/' on its own line
    parts = re.split(r"^\s*/\s*$", ddl_text, flags=re.MULTILINE)
    for idx, part in enumerate(parts):
        chunk = part.strip()
        if not chunk:
            continue
        if idx == 0 and "BEGIN" in chunk.upper() and "END;" in chunk.upper():
            # Strip leading comment lines before BEGIN
            begin_pos = chunk.upper().find("BEGIN")
            statements.append(chunk[begin_pos:])
        else:
            for stmt in chunk.split(";"):
                s = "\n".join(ln for ln in stmt.splitlines() if not ln.strip().startswith("--")).strip()
                if s:
                    statements.append(s)
    return statements


def split_oracle_queries(sql_text: str) -> list[str]:
    """Extract individual SELECT queries from sql/queries.sql."""
    cleaned_lines = [ln for ln in sql_text.splitlines() if not ln.strip().startswith("--")]
    cleaned = "\n".join(cleaned_lines)
    return [q.strip() for q in cleaned.split(";") if q.strip()]


def run_oracle_pipeline() -> dict:
    """Connect to Oracle DB via python-oracledb, deploy schema, load CSVs, and run queries."""
    import oracledb

    user = os.environ["ORACLE_USER"]
    password = os.environ["ORACLE_PASSWORD"]
    dsn = os.environ["ORACLE_DSN"]

    depts, beds, patients, dim_date, fact = prepare_fact_dataframe()

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        cur = conn.cursor()

        # 1. Execute DDL (sql/schema.sql)
        ddl_text = (SQL_DIR / "schema.sql").read_text(encoding="utf-8")
        for stmt in split_oracle_ddl_statements(ddl_text):
            cur.execute(stmt)

        # 2. Bulk load cleaned tables
        cur.executemany(
            "INSERT INTO dim_departments (department_id, department_name, department_code, floor_wing) VALUES (:1, :2, :3, :4)",
            depts[["department_id", "department_name", "department_code", "floor_wing"]].values.tolist(),
        )
        cur.executemany(
            "INSERT INTO dim_beds (bed_id, department_id, bed_type, ward_name, bed_status) VALUES (:1, :2, :3, :4, :5)",
            beds[["bed_id", "department_id", "bed_type", "ward_name", "bed_status"]].values.tolist(),
        )
        cur.executemany(
            "INSERT INTO dim_patients (patient_id, age, gender, blood_group, patient_category, city) VALUES (:1, :2, :3, :4, :5, :6)",
            patients[["patient_id", "age", "gender", "blood_group", "patient_category", "city"]].values.tolist(),
        )
        cur.executemany(
            """
            INSERT INTO dim_date (
                date_key, full_date, year, quarter, month_num, month_name,
                month_short, year_month, day_of_month, day_of_week_num, day_name, is_weekend
            ) VALUES (:1, TO_DATE(:2, 'YYYY-MM-DD'), :3, :4, :5, :6, :7, :8, :9, :10, :11, :12)
            """,
            dim_date[
                [
                    "date_key", "full_date", "year", "quarter", "month_num", "month_name",
                    "month_short", "year_month", "day_of_month", "day_of_week_num", "day_name", "is_weekend",
                ]
            ].values.tolist(),
        )

        fact_rows = []
        for _, r in fact.iterrows():
            fact_rows.append(
                [
                    r["admission_id"],
                    r["patient_id"],
                    r["department_id"],
                    r["bed_id"],
                    int(r["admit_date_key"]),
                    None if pd.isna(r["discharge_date_key"]) else int(r["discharge_date_key"]),
                    r["admission_date"],
                    None if r["discharge_date"] is None else r["discharge_date"],
                    r["occ_end_date"],
                    r["admission_type"],
                    r["admission_status"],
                    int(r["is_same_day_discharge"]),
                    None if pd.isna(r["los_days"]) else int(r["los_days"]),
                    int(r["bed_days"]),
                    r["primary_diagnosis"],
                    r["discharge_outcome"],
                ]
            )
        cur.executemany(
            """
            INSERT INTO fact_admissions (
                admission_id, patient_id, department_id, bed_id,
                admit_date_key, discharge_date_key,
                admission_date, discharge_date, occ_end_date,
                admission_type, admission_status, is_same_day_discharge,
                los_days, bed_days, primary_diagnosis, discharge_outcome
            ) VALUES (
                :1, :2, :3, :4, :5, :6,
                TO_DATE(:7, 'YYYY-MM-DD'),
                CASE WHEN :8 IS NOT NULL THEN TO_DATE(:8, 'YYYY-MM-DD') ELSE NULL END,
                TO_DATE(:9, 'YYYY-MM-DD'),
                :10, :11, :12, :13, :14, :15, :16
            )
            """,
            fact_rows,
        )
        conn.commit()

        # 3. Create reporting views (sql/views.sql)
        views_text = (SQL_DIR / "views.sql").read_text(encoding="utf-8")
        for v_stmt in split_oracle_queries(views_text):
            cur.execute(v_stmt)

        # 4. Validate row counts
        counts = {}
        for tbl in ["dim_departments", "dim_beds", "dim_patients", "dim_date", "fact_admissions"]:
            cur.execute(f"SELECT COUNT(*) FROM {tbl}")
            counts[tbl] = int(cur.fetchone()[0])

        # 5. Execute all 7 queries in sql/queries.sql and export CSVs
        queries = split_oracle_queries((SQL_DIR / "queries.sql").read_text(encoding="utf-8"))
        if len(queries) != len(QUERY_OUTPUT_NAMES):
            raise RuntimeError(f"Expected 7 queries in sql/queries.sql, found {len(queries)}")

        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        for out_name, q_sql in zip(QUERY_OUTPUT_NAMES, queries):
            df_res = pd.read_sql_query(q_sql, conn)
            df_res.columns = [c.lower() for c in df_res.columns]
            df_res.to_csv(RESULTS_DIR / out_name, index=False)

    return {
        "engine": "oracle",
        "executed_at": datetime.now().isoformat(timespec="seconds"),
        "row_counts": counts,
        "outputs": QUERY_OUTPUT_NAMES,
    }


def run_sqlite_mirror_pipeline() -> dict:
    """
    Execute the documented SQLite verification mirror (sql/sqlite_mirror.sql)
    when no live Oracle server is configured locally.
    """
    REF_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    db_path = REF_DIR / "hospital_verification.db"
    if db_path.exists():
        db_path.unlink()

    depts, beds, patients, dim_date, fact = prepare_fact_dataframe()

    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        ddl_sql = (SQL_DIR / "sqlite_mirror.sql").read_text(encoding="utf-8")
        conn.executescript(ddl_sql)

        depts.to_sql("dim_departments", conn, if_exists="append", index=False)
        beds.to_sql("dim_beds", conn, if_exists="append", index=False)
        patients.to_sql("dim_patients", conn, if_exists="append", index=False)
        dim_date.to_sql("dim_date", conn, if_exists="append", index=False)
        fact.to_sql("fact_admissions", conn, if_exists="append", index=False)
        conn.commit()

        counts = {}
        for tbl in ["dim_departments", "dim_beds", "dim_patients", "dim_date", "fact_admissions"]:
            counts[tbl] = int(conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])

        # Verify zero double-booked physical beds via SQL
        overlaps = conn.execute(
            """
            SELECT dt.full_date, f.bed_id, COUNT(*) AS cnt
            FROM dim_date dt
            JOIN fact_admissions f ON dt.full_date BETWEEN f.admission_date AND f.occ_end_date
            GROUP BY dt.full_date, f.bed_id
            HAVING COUNT(*) > 1
            """
        ).fetchall()
        if overlaps:
            raise AssertionError(f"SQL verification detected {len(overlaps)} overlapping bed-day entries!")

        for out_name, q_sql in SQLITE_MIRROR_QUERIES:
            df_res = pd.read_sql_query(q_sql, conn)
            df_res.to_csv(RESULTS_DIR / out_name, index=False)

    return {
        "engine": "sqlite_local_verification_mirror",
        "note": "Executed documented SQLite mirror because ORACLE_DSN/ORACLE_USER/ORACLE_PASSWORD were not configured.",
        "db_path": str(db_path.relative_to(PROJECT_ROOT)),
        "executed_at": datetime.now().isoformat(timespec="seconds"),
        "row_counts": counts,
        "outputs": QUERY_OUTPUT_NAMES,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Load cleaned hospital data and run analytical SQL queries.")
    parser.add_argument(
        "--engine",
        choices=["auto", "oracle", "sqlite"],
        default="auto",
        help="Database engine: 'oracle' (requires ORACLE_* env vars), 'sqlite' (local verification mirror), or 'auto'.",
    )
    args = parser.parse_args()
    load_env_file()

    has_oracle_creds = all(os.environ.get(k) for k in ("ORACLE_USER", "ORACLE_PASSWORD", "ORACLE_DSN"))

    if args.engine == "oracle":
        if not has_oracle_creds:
            raise EnvironmentError(
                "Missing ORACLE_USER, ORACLE_PASSWORD, or ORACLE_DSN environment variables. "
                "Set them outside source code (e.g., in .env) before using --engine oracle."
            )
        summary = run_oracle_pipeline()
    elif args.engine == "sqlite":
        summary = run_sqlite_mirror_pipeline()
    else:
        if has_oracle_creds:
            try:
                summary = run_oracle_pipeline()
            except Exception as exc:
                print(f"[WARN] Oracle connection failed ({exc}). Falling back to documented SQLite verification mirror.")
                summary = run_sqlite_mirror_pipeline()
        else:
            print("[INFO] Oracle credentials not configured in environment; running documented SQLite verification mirror.")
            summary = run_sqlite_mirror_pipeline()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "sql_execution_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(f"SQL execution complete ({summary['engine']}):")
    for tbl, cnt in summary["row_counts"].items():
        print(f"  - {tbl}: {cnt} rows")


if __name__ == "__main__":
    main()
