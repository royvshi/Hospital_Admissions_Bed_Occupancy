# Demo Video Walkthrough Script (3–4 Minutes)

Save your final screen recording inside `demo/demo_video.mp4` (or `.mkv`).

## Scene 1 (0:00–0:40) — Project Overview & Problem Statement
* Show `README.md` or the React Web Portal **Project Overview** tab (`http://localhost:5173/`).
* State your name, B.Tech 2nd-Year Data Analytics profile, Project #14 title, the 3-sentence problem statement, and explicitly note the **100% synthetic CY 2025 dataset** (`82` physical beds, `77` active, `6` departments, `6,018` cleaned admissions).

## Scene 2 (0:40–1:25) — Python Pipeline & Data Quality Auditing
* Open terminal in `Hospital_Admissions_Bed_Occupancy/` and run:
  ```powershell
  .\.venv\Scripts\python.exe src\02_clean_data.py
  .\.venv\Scripts\python.exe src\03_load_oracle.py
  .\.venv\Scripts\python.exe src\04_analysis.py
  .\.venv\Scripts\python.exe tests\test_pipeline.py
  ```
* Highlight `23` data quality rules logged in `reports/data_quality_report.csv`, `6` bed overlaps + `4` patient overlaps caught cleanly, `67` open stays distinguished from errors, `20/20` manual patient LOS check, and **13/13 PASS** in `test_pipeline.py`.

## Scene 3 (1:25–2:15) — Streamlit & React Interactive Dashboards
* Switch to the running **Streamlit Dashboard** (`http://localhost:8501/`) and demonstrate sidebar filters (e.g., filter to `Intensive Care Unit`, showing `550` admissions, `5.83 days` ALOS, `79.80%` BOR, `0 / 11` available beds).
* Show the **React Web Portal** (`http://localhost:5173/`), switching across **Live KPI Dashboard**, **SQL & Star Schema** (`ER_Diagram.png`, `Star_Schema.png`, `Q7 LAG` results), and **Testing & P20 Review**.

## Scene 4 (2:15–3:05) — Excel PivotTables & Power BI Report
* Open `reports/Hospital_Admissions_Analysis.xlsx` in Microsoft Excel.
* Show `KPI_CrossCheck` (`0.00` variance across all 12 formula rows) and toggle Department/Month Slicers on the `Dashboard` sheet.
* Show your 3-page Power BI Desktop report (`powerbi/Hospital_Admissions_Dashboard.pbix`) built from `powerbi/PowerBI_Model_and_DAX_Guide.md`, demonstrating slicers, date drill-down, and department drill-through.

## Scene 5 (3:05–3:30) — Key Insights & Closing
* Summarize actionable recommendations: ICU (`79.80%` annual BOR, `100%` Dec 31 snapshot) and Cardiology (`100%` Dec 31 snapshot) require priority discharge planning, while `39` peak-load days (`≥85%`) cluster heavily in Nov–Jan (`94.81%` peak on `2025-12-13`).
