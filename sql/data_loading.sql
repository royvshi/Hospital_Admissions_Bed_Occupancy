-- ============================================================================
-- data_loading.sql
-- Stage P8: Oracle SQL Data Loading Reference & Post-Load Validation Script
-- ============================================================================
-- NOTE: Bulk loading of cleaned CSV files from data/clean/ into Oracle is
-- automated via Python (src/03_load_oracle.py using python-oracledb executemany).
-- Below is the SQL*Loader / External Table / SQL*Plus reference workflow and
-- mandatory post-load validation checks in Oracle SQL.
-- ============================================================================

/*
-- Option A: SQL*Loader Control File Example (load_admissions.ctl)
OPTIONS (SKIP=1)
LOAD DATA
INFILE '../data/clean/admissions_clean.csv'
INTO TABLE fact_admissions
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    admission_id,
    patient_id,
    department_id,
    department_name FILLER,
    bed_id,
    admission_date DATE "YYYY-MM-DD",
    discharge_date DATE "YYYY-MM-DD" NULLIF discharge_date=BLANKS,
    occ_end_date DATE "YYYY-MM-DD",
    admission_type,
    admission_status,
    is_same_day_discharge,
    los_days NULLIF los_days=BLANKS,
    bed_days,
    primary_diagnosis,
    discharge_outcome,
    admit_date_key "TO_NUMBER(TO_CHAR(:admission_date, 'YYYYMMDD'))",
    discharge_date_key "CASE WHEN :discharge_date IS NOT NULL THEN TO_NUMBER(TO_CHAR(:discharge_date, 'YYYYMMDD')) ELSE NULL END"
)
*/

-- Option B: Sample Oracle SQL INSERT statements illustrating date conversion
-- INSERT INTO dim_departments (department_id, department_name, department_code, floor_wing)
-- VALUES ('DEPT01', 'General Medicine', 'MED', 'Floor 1 - East');
--
-- INSERT INTO fact_admissions (
--     admission_id, patient_id, department_id, bed_id,
--     admit_date_key, discharge_date_key,
--     admission_date, discharge_date, occ_end_date,
--     admission_type, admission_status, is_same_day_discharge,
--     los_days, bed_days, primary_diagnosis, discharge_outcome
-- ) VALUES (
--     'ADM-00001', 'PAT-0001', 'DEPT01', 'BED-MED-001',
--     20250101, 20250104,
--     TO_DATE('2025-01-01', 'YYYY-MM-DD'),
--     TO_DATE('2025-01-04', 'YYYY-MM-DD'),
--     TO_DATE('2025-01-03', 'YYYY-MM-DD'),
--     'Emergency', 'Discharged', 0,
--     3, 3, 'Community-Acquired Pneumonia', 'Recovered'
-- );

-- ----------------------------------------------------------------------------
-- Post-Load Row Count & Integrity Validation Queries
-- ----------------------------------------------------------------------------
SELECT 'dim_departments' AS table_name, COUNT(*) AS row_count FROM dim_departments
UNION ALL
SELECT 'dim_beds' AS table_name, COUNT(*) AS row_count FROM dim_beds
UNION ALL
SELECT 'dim_patients' AS table_name, COUNT(*) AS row_count FROM dim_patients
UNION ALL
SELECT 'dim_date' AS table_name, COUNT(*) AS row_count FROM dim_date
UNION ALL
SELECT 'fact_admissions' AS table_name, COUNT(*) AS row_count FROM fact_admissions;

-- Verify zero physical bed double-booking across all dates
SELECT
    d.full_date,
    f.bed_id,
    COUNT(*) AS simultaneous_patients
FROM dim_date d
JOIN fact_admissions f
    ON d.full_date BETWEEN f.admission_date AND f.occ_end_date
GROUP BY d.full_date, f.bed_id
HAVING COUNT(*) > 1;
