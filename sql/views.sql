-- ============================================================================
-- views.sql
-- Stage P8: Reusable Oracle SQL Views for Hospital Dashboard Reporting
-- ============================================================================

-- 1. Enriched Admissions View (Fact + All Dimensions)
CREATE OR REPLACE VIEW vw_admissions_enriched AS
SELECT
    f.admission_id,
    f.patient_id,
    p.age,
    p.gender,
    p.blood_group,
    p.patient_category,
    p.city,
    f.department_id,
    d.department_name,
    d.department_code,
    d.floor_wing,
    f.bed_id,
    b.bed_type,
    b.ward_name,
    b.bed_status,
    f.admission_date,
    f.discharge_date,
    f.occ_end_date,
    dt.year_month AS admit_year_month,
    dt.month_name AS admit_month_name,
    dt.quarter AS admit_quarter,
    f.admission_type,
    f.admission_status,
    f.is_same_day_discharge,
    f.los_days,
    f.bed_days,
    f.primary_diagnosis,
    f.discharge_outcome
FROM fact_admissions f
JOIN dim_patients p ON f.patient_id = p.patient_id
JOIN dim_departments d ON f.department_id = d.department_id
JOIN dim_beds b ON f.bed_id = b.bed_id
JOIN dim_date dt ON f.admit_date_key = dt.date_key;

-- 2. Department KPI Summary View
CREATE OR REPLACE VIEW vw_department_kpi_summary AS
WITH dept_cap AS (
    SELECT
        d.department_id,
        d.department_name,
        COUNT(*) AS total_beds,
        COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) AS operational_beds,
        COUNT(CASE WHEN b.bed_status = 'Maintenance' THEN 1 END) AS maintenance_beds
    FROM dim_departments d
    JOIN dim_beds b ON d.department_id = b.department_id
    GROUP BY d.department_id, d.department_name
),
dept_fact AS (
    SELECT
        department_id,
        COUNT(*) AS total_admissions,
        SUM(CASE WHEN admission_status = 'Discharged' THEN 1 ELSE 0 END) AS total_discharges,
        SUM(CASE WHEN admission_status = 'Admitted' THEN 1 ELSE 0 END) AS currently_admitted,
        COUNT(DISTINCT CASE WHEN admission_status = 'Admitted' THEN bed_id END) AS occupied_beds_snapshot,
        ROUND(AVG(los_days), 2) AS avg_los_days,
        SUM(bed_days) AS occupied_bed_days
    FROM fact_admissions
    GROUP BY department_id
)
SELECT
    c.department_id,
    c.department_name,
    c.total_beds,
    c.operational_beds,
    c.maintenance_beds,
    NVL(f.total_admissions, 0) AS total_admissions,
    NVL(f.total_discharges, 0) AS total_discharges,
    NVL(f.currently_admitted, 0) AS currently_admitted,
    NVL(f.occupied_beds_snapshot, 0) AS occupied_beds_snapshot,
    c.operational_beds - NVL(f.occupied_beds_snapshot, 0) AS available_beds_snapshot,
    f.avg_los_days,
    NVL(f.occupied_bed_days, 0) AS occupied_bed_days,
    c.operational_beds * 365 AS available_bed_days_2025,
    ROUND((NVL(f.occupied_bed_days, 0) / NULLIF(c.operational_beds * 365, 0)) * 100, 2) AS bor_pct_2025
FROM dept_cap c
LEFT JOIN dept_fact f ON c.department_id = f.department_id;

-- 3. Daily Bed Occupancy View
CREATE OR REPLACE VIEW vw_daily_bed_occupancy AS
SELECT
    dt.full_date AS calendar_date,
    dt.year_month,
    dt.month_name,
    dt.day_name,
    dt.is_weekend,
    COUNT(DISTINCT f.bed_id) AS occupied_beds,
    (SELECT COUNT(*) FROM dim_beds WHERE bed_status = 'Active') AS operational_beds,
    (SELECT COUNT(*) FROM dim_beds WHERE bed_status = 'Active') - COUNT(DISTINCT f.bed_id) AS available_beds,
    ROUND(
        (COUNT(DISTINCT f.bed_id) / NULLIF((SELECT COUNT(*) FROM dim_beds WHERE bed_status = 'Active'), 0)) * 100,
        2
    ) AS daily_bor_pct,
    CASE
        WHEN (COUNT(DISTINCT f.bed_id) / NULLIF((SELECT COUNT(*) FROM dim_beds WHERE bed_status = 'Active'), 0)) * 100 >= 85
            THEN 'Peak Load'
        WHEN (COUNT(DISTINCT f.bed_id) / NULLIF((SELECT COUNT(*) FROM dim_beds WHERE bed_status = 'Active'), 0)) * 100 >= 75
            THEN 'High Load'
        ELSE 'Normal'
    END AS load_category
FROM dim_date dt
LEFT JOIN fact_admissions f
    ON dt.full_date BETWEEN f.admission_date AND f.occ_end_date
GROUP BY dt.full_date, dt.year_month, dt.month_name, dt.day_name, dt.is_weekend;

-- 4. Monthly KPI Trends View (with LAG MoM comparisons)
CREATE OR REPLACE VIEW vw_monthly_kpi_trends AS
WITH monthly_base AS (
    SELECT
        dt.year_month,
        dt.month_num,
        dt.month_name,
        COUNT(DISTINCT dt.full_date) AS days_in_month,
        COUNT(DISTINCT CASE WHEN f.admit_date_key = dt.date_key THEN f.admission_id END) AS monthly_admissions,
        COUNT(DISTINCT CASE WHEN f.discharge_date_key = dt.date_key THEN f.admission_id END) AS monthly_discharges,
        COUNT(f.admission_id) AS occupied_bed_days
    FROM dim_date dt
    LEFT JOIN fact_admissions f
        ON dt.full_date BETWEEN f.admission_date AND f.occ_end_date
    GROUP BY dt.year_month, dt.month_num, dt.month_name
),
cap AS (
    SELECT COUNT(*) AS operational_beds FROM dim_beds WHERE bed_status = 'Active'
)
SELECT
    mb.year_month,
    mb.month_num,
    mb.month_name,
    mb.monthly_admissions,
    mb.monthly_discharges,
    mb.monthly_admissions - mb.monthly_discharges AS net_patient_flow,
    mb.occupied_bed_days,
    mb.days_in_month * cap.operational_beds AS available_bed_days,
    ROUND((mb.occupied_bed_days / NULLIF(mb.days_in_month * cap.operational_beds, 0)) * 100, 2) AS monthly_bor_pct,
    LAG(mb.monthly_admissions) OVER (ORDER BY mb.month_num) AS prev_month_admissions,
    mb.monthly_admissions - LAG(mb.monthly_admissions) OVER (ORDER BY mb.month_num) AS mom_admission_diff
FROM monthly_base mb
CROSS JOIN cap;
