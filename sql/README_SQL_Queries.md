# Oracle SQL Queries Documentation (Stage P8)

This document explains the **purpose, logic, output, sample verified result structure, and Oracle-specific syntax** for every query in [`sql/queries.sql`](queries.sql) and view in [`sql/views.sql`](views.sql).

> **Execution Note:** Oracle SQL scripts (`schema.sql`, `data_loading.sql`, `queries.sql`, `views.sql`) use Oracle 19c+ syntax. Local offline verification executed the separated SQLite mirror (`sqlite_mirror.sql`) via `src/03_load_oracle.py`, saving identical outputs to `reports/sql_results/`.

---

## Query 1 — Total Hospital Admissions & Status / Admission-Type Breakdown
* **Output File:** `reports/sql_results/q1_total_admissions.csv`
* **Purpose:** Answers hospital-wide volume KPIs—total admissions, completed discharges, currently admitted open stays, same-day discharges, encounter mix by admission type, and total occupied bed-days.
* **Logic:** Runs conditional `SUM(CASE WHEN ... THEN 1 ELSE 0 END)` aggregations across `fact_admissions` in a single table scan.
* **Output:** Single-row executive KPI summary (`9` numeric columns).
* **Sample Output Structure (Verified):**
  ```text
  total_admissions | total_discharges | currently_admitted | same_day_discharges | emergency_admissions | elective_admissions | urgent_admissions | referral_admissions | total_occupied_bed_days
  6018             | 5951             | 67                 | 676                 | 3138                 | 1297                | 1004              | 575                 | 20730
  ```
* **Oracle-Specific Syntax:** Standard ANSI aggregates paired with `SUM(CASE ... END)` inside Oracle `fact_admissions` typed with `NUMBER` and `VARCHAR2`.

---

## Query 2 — Average Length of Stay (ALOS) Overall & by Department
* **Output File:** `reports/sql_results/q2_average_length_of_stay.csv`
* **Purpose:** Determines overall and department-specific ALOS (Business Question 1), highlighting which clinical specialties retain patients longest.
* **Logic:** Joins `fact_admissions` to `dim_departments` on `department_id`. Excludes open admissions (`discharge_date IS NULL` evaluates to `NULL`, ignored by `AVG()`), assigns `1` day to same-day discharges (`discharge_date = admission_date`), and computes `discharge_date - admission_date` for multi-day stays. Uses `ROLLUP` to generate both department rows and a hospital-wide `ALL DEPARTMENTS` subtotal row.
* **Output:** 7 rows (`6` departments sorted descending by ALOS + `1` overall summary row).
* **Sample Output Structure (Verified):**
  ```text
  department_name     | completed_admissions | same_day_discharges | avg_length_of_stay_days | min_los_days | max_los_days
  Intensive Care Unit | 539                  | 9                   | 5.83                    | 1            | 14
  Cardiology          | 495                  | 15                  | 4.87                    | 1            | 14
  ...
  ALL DEPARTMENTS     | 5951                 | 676                 | 3.45                    | 1            | 14
  ```
* **Oracle-Specific Syntax:** `NVL(d.department_name, 'ALL DEPARTMENTS')`, `GROUP BY ROLLUP (d.department_name)`, and Oracle direct `DATE - DATE` subtraction returning numeric days.

---

## Query 3 — Department-Wise Bed Occupancy Rate (BOR)
* **Output File:** `reports/sql_results/q3_department_bed_occupancy.csv`
* **Purpose:** Identifies which hospital department has the highest bed occupancy rate relative to its operational capacity (Business Questions 2 & 3).
* **Logic:** Uses two CTEs (`dept_capacity` and `dept_usage`). `dept_capacity` counts `Active` beds (excluding `Maintenance` beds) multiplied by `365` calendar days to obtain `available_bed_days`. `dept_usage` sums occupied bed-days per department including open stays up to `2025-12-31`. Divides `occupied_bed_days / available_bed_days * 100`.
* **Output:** 6 rows ranked descending by `bed_occupancy_rate_pct`.
* **Sample Output Structure (Verified):**
  ```text
  department_id | department_name     | operational_beds | maintenance_beds | total_admissions | occupied_bed_days | available_bed_days | bed_occupancy_rate_pct
  DEPT03        | Intensive Care Unit | 11               | 1                | 550              | 3204              | 4015               | 79.8
  DEPT01        | General Medicine    | 21               | 1                | 1542             | 6077              | 7665               | 79.28
  ...
  DEPT05        | Pediatrics          | 10               | 0                | 769              | 2186              | 3650               | 59.89
  ```
* **Oracle-Specific Syntax:** Oracle ANSI `DATE '2025-12-31'` literal subtraction, `WITH` CTE factoring, floating-point division in Oracle (`NUMBER / NUMBER`), and `NULLIF(..., 0)`.

---

## Query 4 — Monthly Admissions, Discharges, Net Flow & Monthly BOR
* **Output File:** `reports/sql_results/q4_monthly_admissions_discharges.csv`
* **Purpose:** Tracks monthly seasonality in admissions vs discharges and evaluates monthly bed occupancy (Business Questions 4 & 5).
* **Logic:** Computes `monthly_admissions` by `admission_date` month, `monthly_discharges` by `discharge_date` month, and `occupied_bed_days` by joining `dim_date` on `dt.full_date BETWEEN f.admission_date AND f.occ_end_date` so cross-month stays contribute bed-days to the exact calendar month they occur.
* **Output:** 12 chronological rows (`2025-01` through `2025-12`).
* **Sample Output Structure (Verified):**
  ```text
  year_month | month_name | days_in_month | monthly_admissions | monthly_discharges | net_patient_flow | occupied_bed_days | available_bed_days | monthly_bor_pct
  2025-01    | January    | 31            | 553                | 493                | 60               | 1768              | 2387               | 74.07
  ...
  2025-12    | December   | 31            | 565                | 562                | 3                | 1924              | 2387               | 80.6
  ```
* **Oracle-Specific Syntax:** `TO_CHAR(admission_date, 'YYYY-MM')`, `NVL(..., 0)`, `CROSS JOIN`, and `BETWEEN` range join across `DATE` columns.

---

## Query 5 — Daily Bed Occupancy & Peak-Load Days
* **Output File:** `reports/sql_results/q5_daily_occupancy_peak_load.csv`
* **Purpose:** Pinpoints exact calendar dates experiencing peak hospital load (`≥85%` BOR) to guide surge staffing (Business Question 4).
* **Logic:** Joins all `365` calendar dates in `dim_date` with `fact_admissions` (`full_date BETWEEN admission_date AND occ_end_date`), counts `DISTINCT bed_id` per day, subtracts from operational beds (`77`), and classifies load via a `CASE` threshold (`>=85%`, `75–84.9%`, `<75%`).
* **Output:** 365 daily rows sorted descending by `occupied_beds`.
* **Sample Output Structure (Verified):**
  ```text
  calendar_date | year_month | day_name  | occupied_beds | available_beds | operational_beds | daily_bor_pct | load_category
  2025-12-13    | 2025-12    | Saturday  | 73            | 4              | 77               | 94.81         | Peak Load (>=85%)
  2025-11-25    | 2025-11    | Tuesday   | 72            | 5              | 77               | 93.51         | Peak Load (>=85%)
  ```
* **Oracle-Specific Syntax:** `TO_CHAR(d.full_date, 'YYYY-MM-DD')`, `COUNT(DISTINCT f.bed_id)`, and `CASE` tier classification.

---

## Query 6 — Currently Admitted Patients & Bed Availability Snapshot (`2025-12-31`)
* **Output File:** `reports/sql_results/q6_current_patients_bed_availability.csv`
* **Purpose:** Measures end-of-period live bed availability and identifies wards at 100% saturation (Business Question 5).
* **Logic:** Aggregates physical, operational (`Active`), and maintenance beds per department, `LEFT JOIN`s open stays (`admission_status = 'Admitted'`), counts both currently admitted patients and distinct occupied beds, and subtracts from operational beds to yield `available_beds`.
* **Output:** 6 department rows sorted descending by `snapshot_occupancy_pct`.
* **Sample Output Structure (Verified):**
  ```text
  department_id | department_name     | total_physical_beds | operational_beds | maintenance_beds | currently_admitted_patients | occupied_beds | available_beds | snapshot_occupancy_pct
  DEPT03        | Intensive Care Unit | 12                  | 11               | 1                | 11                          | 11            | 0              | 100.0
  DEPT06        | Cardiology          | 10                  | 9                | 1                | 9                           | 9             | 0              | 100.0
  ```
* **Oracle-Specific Syntax:** `NVL(os.occupied_beds, 0)` and `NULLIF(db.operational_beds, 0)`.

---

## Query 7 — Month-over-Month Admission & Occupancy Changes Using `LAG()`
* **Output File:** `reports/sql_results/q7_mom_changes_lag.csv`
* **Purpose:** Quantifies month-over-month acceleration or slowdown in admissions and bed occupancy across CY 2025 (Business Question 4).
* **Logic:** Computes monthly admissions and `monthly_bor_pct` inside CTEs, then applies `LAG(...) OVER (ORDER BY month_num)` to retrieve the prior month's metrics and calculate absolute and percentage differences.
* **Output:** 12 rows (`January`–`December 2025`; January prior-month columns are `NULL`).
* **Sample Output Structure (Verified):**
  ```text
  year_month | month_name | total_admissions | prev_month_admissions | mom_admission_diff | mom_admission_pct_change | monthly_bor_pct | prev_month_bor_pct | mom_bor_point_change
  2025-01    | January    | 553              | NULL                  | NULL               | NULL                     | 74.07           | NULL               | NULL
  2025-02    | February   | 481              | 553                   | -72                | -13.02                   | 79.55           | 74.07              | 5.48
  ...
  2025-12    | December   | 565              | 498                   | 67                 | 13.45                    | 80.6            | 78.61              | 1.99
  ```
* **Oracle-Specific Syntax:** Oracle analytic window function `LAG(expr) OVER (ORDER BY month_num)` combined with `ROUND(..., 2)` and `NULLIF(..., 0)`.
