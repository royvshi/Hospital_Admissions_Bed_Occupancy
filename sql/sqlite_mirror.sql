-- ============================================================================
-- sqlite_mirror.sql
-- Documented SQLite Verification Mirror of Oracle SQL DDL, Views & Queries
-- ============================================================================
-- PURPOSE (per Global Rule B.8):
--   Oracle SQL (sql/schema.sql, sql/queries.sql, sql/views.sql) is the PRIMARY
--   database specification for this project. When no live Oracle DB instance is
--   running locally, this SQLite dialect mirror allows automated local execution
--   and exact numerical cross-verification against Python, Excel, and Power BI.
--   Key Oracle -> SQLite syntax translations:
--     * VARCHAR2 / NUMBER -> TEXT / INTEGER
--     * TO_DATE / DATE '...' -> ISO-8601 TEXT ('YYYY-MM-DD')
--     * DATE1 - DATE2 -> julianday(DATE1) - julianday(DATE2)
--     * NVL(a, b) -> COALESCE(a, b)
--     * TO_CHAR(d, 'YYYY-MM') -> substr(d, 1, 7)
--     * Integer division -> * 100.0 for floating-point BOR percentages
--     * GROUP BY ROLLUP -> UNION ALL summary row
-- ============================================================================

DROP VIEW IF EXISTS vw_monthly_kpi_trends;
DROP VIEW IF EXISTS vw_daily_bed_occupancy;
DROP VIEW IF EXISTS vw_department_kpi_summary;
DROP VIEW IF EXISTS vw_admissions_enriched;

DROP TABLE IF EXISTS fact_admissions;
DROP TABLE IF EXISTS dim_beds;
DROP TABLE IF EXISTS dim_patients;
DROP TABLE IF EXISTS dim_departments;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_departments (
    department_id    TEXT PRIMARY KEY,
    department_name  TEXT NOT NULL UNIQUE,
    department_code  TEXT NOT NULL UNIQUE,
    floor_wing       TEXT NOT NULL
);

CREATE TABLE dim_beds (
    bed_id         TEXT PRIMARY KEY,
    department_id  TEXT NOT NULL REFERENCES dim_departments (department_id),
    bed_type       TEXT NOT NULL,
    ward_name      TEXT NOT NULL,
    bed_status     TEXT NOT NULL CHECK (bed_status IN ('Active', 'Maintenance'))
);

CREATE TABLE dim_patients (
    patient_id        TEXT PRIMARY KEY,
    age               INTEGER NOT NULL CHECK (age BETWEEN 0 AND 120),
    gender            TEXT NOT NULL CHECK (gender IN ('Male', 'Female', 'Other', 'Unknown')),
    blood_group       TEXT NOT NULL,
    patient_category  TEXT NOT NULL CHECK (patient_category IN ('Pediatric', 'Adult', 'Senior')),
    city              TEXT NOT NULL
);

CREATE TABLE dim_date (
    date_key         INTEGER PRIMARY KEY,
    full_date        TEXT NOT NULL UNIQUE,
    year             INTEGER NOT NULL,
    quarter          TEXT NOT NULL,
    month_num        INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name       TEXT NOT NULL,
    month_short      TEXT NOT NULL,
    year_month       TEXT NOT NULL,
    day_of_month     INTEGER NOT NULL,
    day_of_week_num  INTEGER NOT NULL,
    day_name         TEXT NOT NULL,
    is_weekend       INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE fact_admissions (
    admission_id           TEXT PRIMARY KEY,
    patient_id             TEXT NOT NULL REFERENCES dim_patients (patient_id),
    department_id          TEXT NOT NULL REFERENCES dim_departments (department_id),
    bed_id                 TEXT NOT NULL REFERENCES dim_beds (bed_id),
    admit_date_key         INTEGER NOT NULL REFERENCES dim_date (date_key),
    discharge_date_key     INTEGER NULL REFERENCES dim_date (date_key),
    admission_date         TEXT NOT NULL,
    discharge_date         TEXT NULL,
    occ_end_date           TEXT NOT NULL,
    admission_type         TEXT NOT NULL CHECK (admission_type IN ('Emergency', 'Elective', 'Urgent', 'Referral', 'Unknown')),
    admission_status       TEXT NOT NULL CHECK (admission_status IN ('Admitted', 'Discharged')),
    is_same_day_discharge  INTEGER NOT NULL CHECK (is_same_day_discharge IN (0, 1)),
    los_days               INTEGER NULL CHECK (los_days IS NULL OR los_days >= 1),
    bed_days               INTEGER NOT NULL CHECK (bed_days >= 1),
    primary_diagnosis      TEXT NOT NULL,
    discharge_outcome      TEXT NOT NULL,
    CHECK (discharge_date IS NULL OR discharge_date >= admission_date),
    CHECK (occ_end_date >= admission_date)
);

CREATE INDEX idx_sq_fact_dept ON fact_admissions (department_id);
CREATE INDEX idx_sq_fact_bed ON fact_admissions (bed_id);
CREATE INDEX idx_sq_fact_pat ON fact_admissions (patient_id);
CREATE INDEX idx_sq_fact_dates ON fact_admissions (admission_date, occ_end_date);
CREATE INDEX idx_sq_fact_status ON fact_admissions (admission_status);
