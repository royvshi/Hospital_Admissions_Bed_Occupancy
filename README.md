# Hospital Admissions and Bed Occupancy Dashboard (Project No. 14)

## 1. Project Title
**Hospital Admissions and Bed Occupancy Dashboard** — End-to-End Healthcare Data Analytics Solution (Python, Oracle SQL, Microsoft Excel, Power BI, and Streamlit)

---

## 2. Introduction
Inpatient hospital beds are expensive, capacity-constrained clinical assets. Unmonitored admission surges, prolonged length of stay, or delayed discharges can push critical departments over safe capacity thresholds, causing emergency bottlenecks and postponed surgeries. This project implements a complete, reproducible healthcare data analytics pipeline—from raw data generation and Pandas quality auditing to Oracle SQL star-schema modeling, Python KPI computation, automated testing, and multi-tool interactive dashboards—designed for hospital administrators and operations supervisors.

---

## 3. Problem Statement
Hospitals frequently experience imbalances in bed allocation because patient admission volumes, department-level length of stay, and discharge patterns are tracked in fragmented records rather than a unified analytical system. Without accurate visibility into Average Length of Stay (ALOS), Bed Occupancy Rate (BOR), same-day discharges, open admissions, and peak-load periods, hospital administrators struggle to anticipate ward bottlenecks and allocate beds proactively. This project aims to design and build an end-to-end Hospital Admissions and Bed Occupancy Analytics solution using Python, Oracle SQL, Power BI, Excel, and Streamlit to transform raw admission logs into validated KPIs and interactive operational dashboards.

---

## 4. Objectives
1. **Data Cleaning & Quality Auditing:** Clean and validate 100% of raw patient, department, bed, and admission CSV files in Python (`pandas`) without silent record deletion, logging every anomaly and rule to `reports/data_quality_report.csv` and verifying 20 sample patients manually.
2. **Database Design & Oracle SQL Analytics:** Build a normalized star-schema database (`dim_departments`, `dim_beds`, `dim_patients`, `dim_date`, `fact_admissions`) with Oracle SQL DDL, reporting views, and 7 analytical queries (including `JOIN`, `GROUP BY`, `CASE`, date arithmetic, and `LAG()` window functions).
3. **Cross-Platform KPI Reconciliation:** Calculate ALOS, BOR, bed-days, available beds, monthly flow, and peak-load days with zero variance across Python, SQL, Excel formulas, and Power BI DAX measures.
4. **Interactive Decision Dashboards:** Deliver a live Streamlit dashboard, an Excel PivotTable & Slicer workbook, and a 3-page Power BI model & report blueprint.

---

## 5. Technologies Used
* **Python 3.14:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `openpyxl`, `python-docx`, `streamlit`, `plotly`, `oracledb`, `pytest`, `nbconvert`
* **Database & SQL:** Oracle SQL (primary DDL, views, queries) + SQLite 3 (documented local verification mirror)
* **Business Intelligence & Spreadsheets:** Microsoft Excel (Power Query, PivotTables, PivotCharts, Slicers, `COUNTIFS`/`SUMIFS`/`AVERAGEIFS`), Microsoft Power BI Desktop (Star Schema & DAX)
* **Version Control:** Git & GitHub

---

## 6. Dataset Information
* **Public Datasets Evaluated:** Three public datasets were reviewed prior to generation (`data/reference/public_datasets_evaluation.md`):
  1. *Healthcare Dataset* (Kaggle `prasad22/healthcare-dataset`, CC0, 10,000 rows) — lacks department master, bed inventory, and open admissions.
  2. *MIMIC-IV* (PhysioNet, Credentialed License 1.5.0, ~431,231 admissions) — restricted credentialed data, shifted anchor dates, lacks hospital-wide ward capacity.
  3. *NY SPARCS Inpatient Discharges* (Health Data NY, ~2.1M–2.3M rows/yr) — exact dates redacted under HIPAA Safe Harbor, lacks `patient_id` and `bed_id`.
* **Synthetic Dataset Used:** Because no public dataset provided the complete multi-table schema with physical bed capacity and edge-case test records, a **100% synthetic dataset** (Calendar Year 2025: `2025-01-01` to `2025-12-31`, fixed seed `42`, zero real PII) was generated via `src/01_generate_data.py`:
  * `departments.csv`: 6 rows (6 clinical departments)
  * `beds.csv`: 82 physical beds (`77 Active` operational beds, `5 Maintenance` beds)
  * `patients.csv`: 2,510 raw rows → **2,500** cleaned unique patients (`10` quarantined: 8 exact duplicates, 2 missing PKs)
  * `admissions.csv`: 6,068 raw rows → **6,018** cleaned admissions (`50` quarantined: duplicates, bad dates, negative LOS, orphan FKs, maintenance-bed/mismatch errors, 6 physical bed overlaps, 4 patient overlaps)

---

## 7. KPI Definitions
* **Average Length of Stay (ALOS):** Mean `los_days` over completed (`Discharged`) admissions. Same-day discharges (`admission_date == discharge_date`) equal **1 day**. Open admissions (`discharge_date IS NULL`) are excluded from ALOS.
* **Occupied Bed-Days:** Sum of calendar days `[admission_date, occ_end_date]` within CY 2025, where `occ_end_date = admission_date` (same-day), `discharge_date - 1 day` (multi-day discharged), or `2025-12-31` (currently admitted).
* **Available Bed-Days (Denominator):** `Operational Active Beds (77) × Days in Period (365) = 28,105 bed-days` (`5` Maintenance beds excluded).
* **Bed Occupancy Rate (BOR %):** `(Occupied Bed-Days / Available Bed-Days) × 100`.
* **Available Beds (Snapshot 2025-12-31):** `Operational Active Beds − DISTINCT(bed_id of Currently Admitted patients)`.

---

## 8. Key Results (Verified from Cleaned CY 2025 Synthetic Data)
| Metric | Verified Result |
| :--- | :--- |
| **Total Admissions (CY 2025)** | **6,018** |
| **Total Discharges** | **5,951** |
| **Currently Admitted Patients (as of 2025-12-31)** | **67** (occupying **67** distinct Active beds) |
| **Available Beds (Snapshot 2025-12-31)** | **10 / 77** operational beds (**87.01%** snapshot occupancy) |
| **Same-Day Discharges** | **676** (11.23% of total admissions) |
| **Average Length of Stay (ALOS)** | **3.45 days** |
| **Total Occupied Bed-Days / Available Bed-Days** | **20,730 / 28,105** |
| **Overall Bed Occupancy Rate (BOR)** | **73.76%** |
| **Highest Annual BOR Department** | **Intensive Care Unit (ICU) — 79.80%** (ALOS: 5.83 days) |
| **Highest Volume Department** | **Emergency — 1,611 admissions** (ALOS: 1.63 days, BOR: 65.26%) |
| **Lowest Annual BOR Department** | **Pediatrics — 59.89%** (ALOS: 2.85 days) |
| **Peak Month** | **December 2025 — 565 admissions** (+13.45% MoM), **80.60% BOR** |
| **Peak-Load Days (≥85% Daily BOR)** | **39 days**; absolute peak on **2025-12-13 (73 / 77 beds = 94.81%)** |

---

## 9. Folder Structure
```text
Hospital_Admissions_Bed_Occupancy/
├── data/
│   ├── raw/                     # Raw synthetic CSVs + generation_metadata.json (untouched)
│   ├── clean/                   # Cleaned star-schema CSVs, quarantine logs, overlap_audit.csv
│   └── reference/               # Public dataset evaluation, 20-patient manual check, SQLite mirror DB
├── docs/
│   ├── 01_Synopsis.docx
│   ├── 02_SRS.docx
│   ├── Data_Dictionary.xlsx
│   ├── Work_Plan.xlsx
│   ├── ER_Diagram.png
│   ├── Star_Schema.png
│   ├── Final_Project_Report.docx
│   ├── Project_14_Executive_Report.pdf
│   └── Dataset_Proof_and_Metadata_Report.pdf
├── notebooks/
│   └── hospital_analysis.ipynb
├── src/
│   ├── 01_generate_data.py
│   ├── 02_clean_data.py
│   ├── 03_load_oracle.py
│   └── 04_analysis.py
├── sql/
│   ├── schema.sql               # Primary Oracle SQL DDL
│   ├── data_loading.sql         # Oracle SQL*Loader & validation checks
│   ├── queries.sql              # 7 Oracle analytical queries (incl. LAG)
│   ├── views.sql                # 4 Oracle reporting views
│   ├── sqlite_mirror.sql        # Documented offline SQLite mirror DDL
│   └── README_SQL_Queries.md    # Purpose, logic, output & Oracle syntax guide for Q1-Q7
├── .streamlit/
│   └── config.toml              # Streamlit Healthcare theme & headless Cloud config
├── app/
│   └── streamlit_app.py
├── web/                         # React + Vite interactive web dashboard & P1-P20 portal
│   ├── public/                  # Synced cleaned CSVs, KPIs, SQL outputs & PNG diagrams/charts
│   ├── src/                     # React components, pages, and client-side KPI engine
│   └── package.json
├── powerbi/
│   ├── PowerBI_Model_and_DAX_Guide.md
│   └── hospital_theme.json
├── reports/
│   ├── charts/                  # 4 high-DPI PNG charts
│   ├── sql_results/             # 7 SQL query result CSVs + execution summary
│   ├── kpis.json
│   ├── data_quality_report.csv
│   ├── test_results.csv
│   ├── Hospital_Admissions_Analysis.xlsx
│   └── final_review.md
├── tests/
│   └── test_pipeline.py
├── demo/
│   └── DEMO_SCRIPT.md           # 3-4 min demo recording script (video pending capture)
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 10. Installation Instructions
1. Ensure **Python 3.10+** (tested on Python 3.14.2) and **Git** are installed.
2. Clone or navigate into `Hospital_Admissions_Bed_Occupancy/`.
3. Create and activate the virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
4. Install exact pinned dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

---

## 11. How to Run the Project in Five Steps
```powershell
# Step 1: Generate synthetic raw CSV datasets into data/raw/
.\.venv\Scripts\python.exe src\01_generate_data.py

# Step 2: Clean data, detect overlaps, and generate reports/data_quality_report.csv
.\.venv\Scripts\python.exe src\02_clean_data.py

# Step 3: Load database tables and run all 7 analytical SQL queries
.\.venv\Scripts\python.exe src\03_load_oracle.py

# Step 4: Compute KPIs (reports/kpis.json) and render 4 PNG charts
.\.venv\Scripts\python.exe src\04_analysis.py

# Step 5: Run all 13 automated tests and launch the Streamlit dashboard
.\.venv\Scripts\python.exe tests\test_pipeline.py
.\.venv\Scripts\streamlit.exe run app\streamlit_app.py
```

---

## 12. Oracle Database Setup
1. Provision an Oracle Database 19c / 21c / 23ai Free instance and create a schema user.
2. Supply credentials strictly outside source code via environment variables or an untracked `.env` file:
   ```env
   ORACLE_USER=hospital_analytics
   ORACLE_PASSWORD=<your_password>
   ORACLE_DSN=localhost:1521/FREEPDB1
   ```
3. Run `.\.venv\Scripts\python.exe src\03_load_oracle.py --engine oracle`.
   * *Note:* When no Oracle server is running locally (`--engine auto` default), `03_load_oracle.py` logs a warning and runs the clearly separated SQLite verification mirror (`sql/sqlite_mirror.sql` → `data/reference/hospital_verification.db`) so all 7 SQL query CSVs and Python-vs-SQL checks remain verifiable offline.

---

## 13. Dashboard Instructions
* **React Web Application (`web/`):** Run `cd web && npm install && npm run dev` and open `http://localhost:5173` for the full multi-page dashboard & project portal (`Overview`, `Live KPI Dashboard`, `Data & Quality Audit`, `SQL & Star Schema`, `Power BI/Excel/Python`, `Validation & P20 Review`).
* **Streamlit Local & Cloud Deployment (`app/streamlit_app.py`, `.streamlit/config.toml`):**
  * **Live Deployed App:** https://hospitaladmissionsbedoccupancy-bbdrbn5yuqgum3z4sanp76.streamlit.app/
  * **Run Locally:** Launch `.\.venv\Scripts\streamlit.exe run app\streamlit_app.py` and open `http://localhost:8501/`.
  * **Deploy on Streamlit Community Cloud (`share.streamlit.io`):**
    1. Push this repository to GitHub (`git push -u origin main`).
    2. Sign in to [share.streamlit.io](https://share.streamlit.io) and click **Create app → Yup, I have an app**.
    3. Select your GitHub repository/branch and set **Main file path** to `app/streamlit_app.py` (Python `3.14` or `3.13`).
    4. Click **Deploy!** (uses `.streamlit/config.toml` and `requirements.txt` automatically).
* **Excel (`reports/Hospital_Admissions_Analysis.xlsx`):** Open in Microsoft Excel. View the `Dashboard` sheet (KPI cards, PivotCharts, and Department/Month/Admission Type slicers), `PivotTables`, `KPI_CrossCheck` (live `COUNTIFS`/`SUMIF`/`AVERAGEIFS` verification), and `Power_Query_Guide`.
* **Power BI (`powerbi/PowerBI_Model_and_DAX_Guide.md` & `powerbi/hospital_theme.json`):** Follow the click-by-click instructions in Power BI Desktop to import `data/clean/*.csv`, import `powerbi/hospital_theme.json`, create the Star Schema relationships, paste the 11 verified DAX measures, and build the 3-page report, then save as `powerbi/Hospital_Admissions_Dashboard.pbix`.

---

## 14. Assumptions
1. Reporting period covers `2025-01-01` to `2025-12-31` (`365` days).
2. BOR denominator uses `77` Active operational beds (`5` Maintenance beds excluded).
3. Same-day discharges consume `1` bed-day (`los_days = 1`, `bed_days = 1`).
4. Missing `discharge_date` values on valid 2025 admissions represent currently admitted patients (`admission_status = 'Admitted'`), not errors.
5. Overlapping physical bed assignments and overlapping patient stays are quarantined and logged in `data/clean/overlap_audit.csv`.

---

## 15. Data Limitations
* Data is **synthetic** (generated via Poisson/Gamma distributions with seed `42`), not clinical hospital EHR telemetry.
* Dates are modeled at calendar-day granularity without hour/minute admission and discharge timestamps.
* Local SQL execution used the SQLite verification mirror because an Oracle Database instance was not running on the local machine; `.pbix` binary assembly requires Power BI Desktop.

---

## 16. Testing Information
Run `.\.venv\Scripts\python.exe tests\test_pipeline.py` (or `.\.venv\Scripts\pytest.exe`).
* **Status:** **13 / 13 checks PASSED** (`reports/test_results.csv`), covering PK uniqueness, zero missing required fields, date validation, same-day discharges, open stays, overlap quarantine (`6` bed + `4` patient overlaps caught, `0` remaining), FK and bed-department integrity, Python-vs-SQL reconciliation (`0.0000` diff), and **20/20** manual LOS verification (`data/reference/manual_los_verification_20_patients.csv`).

---

## 17. AI Usage Declaration
This project used an AI coding assistant to help draft documentation, structure modular Python/SQL/DAX scripts, and automate validation checks. All synthetic data assumptions, KPI formulas, SQL logic, Excel calculations, and test outputs were executed and verified locally against project data.

---

## 18. GitHub Repository & Live Dashboard Links
* **GitHub Repository:** https://github.com/royvshi/Hospital_Admissions_Bed_Occupancy
* **Live Streamlit Dashboard:** https://hospitaladmissionsbedoccupancy-bbdrbn5yuqgum3z4sanp76.streamlit.app/

---

## 19. Demo Video Link
`[Placeholder — Record walkthrough video into demo/ and insert link here]`
