# Public Hospital Admissions Datasets Evaluation (Stage P4)

Before generating a controlled synthetic dataset, three real public hospital admission/discharge datasets were researched and evaluated against the project's schema and KPI requirements (Average Length of Stay, Bed Occupancy Rate, department-level capacity, same-day discharges, open admissions, and overlap detection).

---

## Summary Comparison

| Criterion | 1. Healthcare Dataset (Kaggle) | 2. MIMIC-IV (`hosp/admissions`) | 3. NY SPARCS Inpatient Discharges |
| :--- | :--- | :--- | :--- |
| **Original Source** | Kaggle (Prasad Patil) | MIT LCP / PhysioNet | New York State Dept. of Health (Health Data NY) |
| **Download Link** | https://www.kaggle.com/datasets/prasad22/healthcare-dataset | https://physionet.org/content/mimiciv/ | https://health.data.ny.gov/ (SPARCS De-Identified) |
| **License** | CC0: Public Domain | PhysioNet Credentialed Health Data License 1.5.0 | Health Data NY Open Data / ODbL-aligned (attribution required) |
| **Verified Record Count** | 10,000 rows (initial release; synthetic) | ~299,712 patients; ~431,231 admissions; ~73,181 ICU stays | ~2.1M–2.3M inpatient discharges per calendar year |
| **Admission & Discharge Dates** | Yes (`Date of Admission`, `Discharge Date`) | Yes (`admittime`, `dischtime`, date-shifted) | No (redacted to `Discharge Year` and `Length of Stay` only) |
| **Department & Bed Inventory** | Partial (`Room Number` only; no department or bed capacity) | ICU module only (no hospital-wide physical bed capacity) | No (`Facility Name` & `MDC`, no bed inventory) |
| **Open Admissions (`NULL` discharge)** | No | Minimal/unsuitable for daily bed census | No |
| **Suitability for Project 14** | Low–Medium (useful for basic LOS practice only) | Low for B.Tech open repo (credentialed + lacks ward bed capacity) | Low for occupancy (lacks exact dates, patient IDs, bed IDs) |

---

## Detailed Evaluation

### 1. Healthcare Dataset (`prasad22/healthcare-dataset`)
* **Original Source:** Kaggle (uploaded by Prasad Patil).
* **Download Link:** https://www.kaggle.com/datasets/prasad22/healthcare-dataset
* **License:** CC0: Public Domain.
* **Available Columns (15):** `Name`, `Age`, `Gender`, `Blood Type`, `Medical Condition`, `Date of Admission`, `Doctor`, `Hospital`, `Insurance Provider`, `Billing Amount`, `Room Number`, `Admission Type`, `Discharge Date`, `Medication`, `Test Results`.
* **Number of Records:** 10,000 rows (synthetic patient records).
* **Suitability:** Helpful for beginner single-table exploration, but insufficient for a multi-table relational star schema (`Patients`, `Departments`, `Beds`, `Admissions`) and bed occupancy rate calculations.
* **Missing Fields / Limitations:**
  * Lacks `patient_id` (uses non-unique `Name`), `department_id`, `department_name`, `bed_id`, `bed_type`, and `bed_status`.
  * Lacks total operational bed counts per department, making **Bed Occupancy Rate (BOR)** impossible to compute without inventing capacity.
  * Contains no open admissions (`discharge_date IS NULL`) or controlled overlapping-stay test cases.

### 2. MIMIC-IV Clinical Database (`hosp/admissions.csv`)
* **Original Source:** MIT Laboratory for Computational Physiology, hosted on PhysioNet.
* **Download Link:** https://physionet.org/content/mimiciv/
* **License:** PhysioNet Credentialed Health Data License 1.5.0 (requires account verification, CITI human subjects protection training, and signed Data Use Agreement prohibiting redistribution).
* **Available Columns (`hosp/admissions.csv`):** `subject_id`, `hadm_id`, `admittime`, `dischtime`, `deathtime`, `admission_type`, `admit_provider_id`, `admission_location`, `discharge_location`, `insurance`, `language`, `marital_status`, `race`, `edregtime`, `edouttime`, `hospital_expire_flag`.
* **Number of Records:** ~299,712 patients, ~431,231 hospital admissions, and ~73,181 ICU stays.
* **Suitability:** Industry gold standard for clinical research, but impractical as the direct raw CSV bundle for a B.Tech 2nd-year GitHub portfolio project.
* **Missing Fields / Limitations:**
  * Credentialed access prohibits publishing raw CSVs in a public GitHub repository.
  * Dates are randomly shifted per patient into future anchor years for de-identification, preventing true calendar-year monthly peak-load analysis.
  * Lacks general-ward physical `bed_id` and operational hospital bed capacity across all hospital departments.

### 3. Hospital Inpatient Discharges (SPARCS De-Identified)
* **Original Source:** New York State Department of Health (Health Data NY / HealthData.gov).
* **Download Link:** https://health.data.ny.gov/ (Search: *Hospital Inpatient Discharges (SPARCS De-Identified)*).
* **License:** Health Data NY Open Data Terms / Public Domain / ODbL-aligned open government data (attribution to NYSDOH / SPARCS required).
* **Available Columns (~33–34):** `Health Service Area`, `Hospital County`, `Permanent Facility Id`, `Facility Name`, `Age Group`, `Zip Code - 3 digits`, `Gender`, `Race`, `Ethnicity`, `Length of Stay`, `Type of Admission`, `Patient Disposition`, `Discharge Year`, `CCS/CCSR Diagnosis`, `APR DRG/MDC`, `APR Severity of Illness`, `Source of Payment`, `Total Charges`, `Total Costs`.
* **Number of Records:** ~2.1 million to 2.3 million inpatient discharges per reporting year.
* **Suitability:** Excellent for macro diagnosis/charge analytics, but unsuitable for daily bed occupancy, SQL date-difference LOS validation, and bed-level overlap testing.
* **Missing Fields / Limitations:**
  * Exact `admission_date` and `discharge_date` are redacted under HIPAA Safe Harbor de-identification.
  * Lacks `patient_id`, `bed_id`, `bed_status`, and operational bed capacity per ward/department.
  * Excludes open/currently admitted patients (`discharge_date IS NULL`).

---

## Decision: Controlled Synthetic Dataset Generation

Because **none** of the evaluated public datasets simultaneously provide exact admission/discharge dates, normalized `Patients` / `Departments` / `Beds` / `Admissions` tables, operational bed capacity denominators, open admissions, and intentional data-quality test cases without licensing restrictions, this project generates a **fully reproducible, explicitly labeled synthetic hospital dataset** via `src/01_generate_data.py` (fixed seed `42`) inside `data/raw/`.
