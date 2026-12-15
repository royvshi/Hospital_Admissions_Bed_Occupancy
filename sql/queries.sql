-- ============================================================================
-- queries.sql
-- Stage P8: Seven Core Oracle SQL Analytical Queries
-- Reporting Period: 2025-01-01 to 2025-12-31 (365 days)
-- Operational Bed Capacity: 77 Active Beds (out of 82 physical beds)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 1: Total Hospital Admissions & Status / Admission-Type Breakdown
-- ----------------------------------------------------------------------------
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
FROM fact_admissions;

-- ----------------------------------------------------------------------------
-- QUERY 2: Average Length of Stay (ALOS) Overall & by Department
-- Note: Same-day discharges (discharge_date = admission_date) count as 1 day.
-- ----------------------------------------------------------------------------
SELECT
    NVL(d.department_name, 'ALL DEPARTMENTS') AS department_name,
    COUNT(CASE WHEN f.discharge_date IS NOT NULL THEN 1 END) AS completed_admissions,
    SUM(CASE WHEN f.is_same_day_discharge = 1 THEN 1 ELSE 0 END) AS same_day_discharges,
    ROUND(
        AVG(
            CASE
                WHEN f.discharge_date IS NULL THEN NULL
                WHEN f.discharge_date = f.admission_date THEN 1
                ELSE (f.discharge_date - f.admission_date)
            END
        ),
        2
    ) AS avg_length_of_stay_days,
    MIN(
        CASE
            WHEN f.discharge_date IS NULL THEN NULL
            WHEN f.discharge_date = f.admission_date THEN 1
            ELSE (f.discharge_date - f.admission_date)
        END
    ) AS min_los_days,
    MAX(
        CASE
            WHEN f.discharge_date IS NULL THEN NULL
            WHEN f.discharge_date = f.admission_date THEN 1
            ELSE (f.discharge_date - f.admission_date)
        END
    ) AS max_los_days
FROM fact_admissions f
JOIN dim_departments d
    ON f.department_id = d.department_id
GROUP BY ROLLUP (d.department_name)
ORDER BY
    CASE WHEN d.department_name IS NULL THEN 1 ELSE 0 END,
    avg_length_of_stay_days DESC;

-- ----------------------------------------------------------------------------
-- QUERY 3: Department-Wise Bed Occupancy Rate (BOR)
-- Formula: BOR (%) = (Occupied Bed-Days / (Operational Beds * 365)) * 100
-- ----------------------------------------------------------------------------
WITH dept_capacity AS (
    SELECT
        d.department_id,
        d.department_name,
        COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) AS operational_beds,
        COUNT(CASE WHEN b.bed_status = 'Maintenance' THEN 1 END) AS maintenance_beds,
        COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) * 365 AS available_bed_days
    FROM dim_departments d
    JOIN dim_beds b
        ON d.department_id = b.department_id
    GROUP BY d.department_id, d.department_name
),
dept_usage AS (
    SELECT
        department_id,
        COUNT(*) AS total_admissions,
        SUM(
            CASE
                WHEN discharge_date IS NULL THEN (DATE '2025-12-31' - admission_date) + 1
                WHEN discharge_date = admission_date THEN 1
                ELSE (discharge_date - admission_date)
            END
        ) AS occupied_bed_days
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
    ROUND((u.occupied_bed_days / NULLIF(c.available_bed_days, 0)) * 100, 2) AS bed_occupancy_rate_pct
FROM dept_capacity c
JOIN dept_usage u
    ON c.department_id = u.department_id
ORDER BY bed_occupancy_rate_pct DESC;

-- ----------------------------------------------------------------------------
-- QUERY 4: Monthly Admissions, Discharges, Bed-Days & Monthly BOR
-- Expands bed-days across DIM_DATE so multi-month stays attribute accurately.
-- ----------------------------------------------------------------------------
WITH monthly_admits AS (
    SELECT
        TO_CHAR(admission_date, 'YYYY-MM') AS year_month,
        COUNT(*) AS monthly_admissions
    FROM fact_admissions
    GROUP BY TO_CHAR(admission_date, 'YYYY-MM')
),
monthly_discharges AS (
    SELECT
        TO_CHAR(discharge_date, 'YYYY-MM') AS year_month,
        COUNT(*) AS monthly_discharges
    FROM fact_admissions
    WHERE discharge_date IS NOT NULL
    GROUP BY TO_CHAR(discharge_date, 'YYYY-MM')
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
    SELECT COUNT(*) AS operational_beds
    FROM dim_beds
    WHERE bed_status = 'Active'
)
SELECT
    mb.year_month,
    mb.month_name,
    mb.days_in_month,
    NVL(ma.monthly_admissions, 0) AS monthly_admissions,
    NVL(md.monthly_discharges, 0) AS monthly_discharges,
    NVL(ma.monthly_admissions, 0) - NVL(md.monthly_discharges, 0) AS net_patient_flow,
    mb.occupied_bed_days,
    mb.days_in_month * ac.operational_beds AS available_bed_days,
    ROUND((mb.occupied_bed_days / NULLIF(mb.days_in_month * ac.operational_beds, 0)) * 100, 2) AS monthly_bor_pct
FROM monthly_bed_days mb
CROSS JOIN active_cap ac
LEFT JOIN monthly_admits ma ON mb.year_month = ma.year_month
LEFT JOIN monthly_discharges md ON mb.year_month = md.year_month
ORDER BY mb.month_num;

-- ----------------------------------------------------------------------------
-- QUERY 5: Daily Bed Occupancy & Peak-Load Days (Top Load Analysis)
-- ----------------------------------------------------------------------------
WITH active_cap AS (
    SELECT COUNT(*) AS operational_beds
    FROM dim_beds
    WHERE bed_status = 'Active'
),
daily_occ AS (
    SELECT
        dt.full_date,
        dt.year_month,
        dt.day_name,
        dt.is_weekend,
        COUNT(DISTINCT f.bed_id) AS occupied_beds
    FROM dim_date dt
    LEFT JOIN fact_admissions f
        ON dt.full_date BETWEEN f.admission_date AND f.occ_end_date
    GROUP BY dt.full_date, dt.year_month, dt.day_name, dt.is_weekend
)
SELECT
    TO_CHAR(d.full_date, 'YYYY-MM-DD') AS calendar_date,
    d.year_month,
    d.day_name,
    d.occupied_beds,
    ac.operational_beds - d.occupied_beds AS available_beds,
    ac.operational_beds,
    ROUND((d.occupied_beds / ac.operational_beds) * 100, 2) AS daily_bor_pct,
    CASE
        WHEN (d.occupied_beds / ac.operational_beds) * 100 >= 85 THEN 'Peak Load (>=85%)'
        WHEN (d.occupied_beds / ac.operational_beds) * 100 >= 75 THEN 'High Load (75-84.9%)'
        ELSE 'Normal (<75%)'
    END AS load_category
FROM daily_occ d
CROSS JOIN active_cap ac
ORDER BY d.occupied_beds DESC, d.full_date ASC;

-- ----------------------------------------------------------------------------
-- QUERY 6: Currently Admitted Patients & Bed Availability Snapshot (2025-12-31)
-- ----------------------------------------------------------------------------
WITH dept_beds AS (
    SELECT
        d.department_id,
        d.department_name,
        COUNT(*) AS total_physical_beds,
        COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) AS operational_beds,
        COUNT(CASE WHEN b.bed_status = 'Maintenance' THEN 1 END) AS maintenance_beds
    FROM dim_departments d
    JOIN dim_beds b
        ON d.department_id = b.department_id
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
    NVL(os.currently_admitted_patients, 0) AS currently_admitted_patients,
    NVL(os.occupied_beds, 0) AS occupied_beds,
    db.operational_beds - NVL(os.occupied_beds, 0) AS available_beds,
    ROUND((NVL(os.occupied_beds, 0) / NULLIF(db.operational_beds, 0)) * 100, 2) AS snapshot_occupancy_pct
FROM dept_beds db
LEFT JOIN open_stays os
    ON db.department_id = os.department_id
ORDER BY snapshot_occupancy_pct DESC;

-- ----------------------------------------------------------------------------
-- QUERY 7: Month-over-Month Admission & Occupancy Changes Using LAG()
-- ----------------------------------------------------------------------------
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
        ROUND((occupied_bed_days / NULLIF(available_bed_days, 0)) * 100, 2) AS monthly_bor_pct
    FROM monthly_metrics
)
SELECT
    year_month,
    month_name,
    total_admissions,
    LAG(total_admissions) OVER (ORDER BY month_num) AS prev_month_admissions,
    total_admissions - LAG(total_admissions) OVER (ORDER BY month_num) AS mom_admission_diff,
    ROUND(
        ((total_admissions - LAG(total_admissions) OVER (ORDER BY month_num))
         / NULLIF(LAG(total_admissions) OVER (ORDER BY month_num), 0)) * 100,
        2
    ) AS mom_admission_pct_change,
    monthly_bor_pct,
    LAG(monthly_bor_pct) OVER (ORDER BY month_num) AS prev_month_bor_pct,
    ROUND(monthly_bor_pct - LAG(monthly_bor_pct) OVER (ORDER BY month_num), 2) AS mom_bor_point_change
FROM monthly_bor
ORDER BY month_num;
