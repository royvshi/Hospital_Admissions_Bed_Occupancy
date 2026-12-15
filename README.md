# Project No. 14: Hospital Admissions and Bed Occupancy Dashboard

End-to-end **Project No. 14 Analytics & Business Intelligence** solution built by **Royal Vshishtha** (Roll No: `2500321530161`, 2nd-Year B.Tech Data Analytics, **HCLTech Career Shaper**), updated cleanly to process your active transactional CSV dataset (`retail_customer_sales_dataset.csv`).

Transforms raw multi-format transactional data (`7,084` records across `24` columns) into a clean Star Schema data warehouse, reconciled Oracle SQL views, Python Matplotlib visualizations, automated Pytest verification, dual academic PDF reports (`Project_14_Executive_Report.pdf` & `Dataset_Proof_and_Metadata_Report.pdf`), and an interactive React + Streamlit web portal.

---

## Live Deployment & Repository Links

- **Interactive Web Dashboard (Streamlit Cloud):** https://hospitaladmissionsbedoccupancy-bbdrbn5yuqgum3z4sanp76.streamlit.app/
- **GitHub Repository:** https://github.com/royvshi/Hospital_Admissions_Bed_Occupancy

---

## Verified Key Performance Indicators (USD)

| Metric | Verified Value | Audit Notes |
| --- | --- | --- |
| **Raw Input Records** | `7,084` | `retail_customer_sales_dataset.csv` (`24` columns) |
| **Clean Fact Transactions** | `6,985` | `84` duplicate PKs + `15` negative delivery dates quarantined (`99`) |
| **Distinct Active Customers** | `1,576` | Mapped to `DIM_CUSTOMERS` across 5 Age Cohorts |
| **Total Units Sold** | `21,026` | Avg `3.01` units per order across `25` products (`5` categories) |
| **Total Gross Sales** | `$95,474,204.29` | `Quantity * Unit_Price` |
| **Total Discounts Granted** | `$18,881,063.40` | Avg discount `20.0%` (`76` missing/invalid discounts recovered) |
| **Total Net Sales** | `$76,593,140.89` | `100%` parity across Pandas, SQLite & Oracle SQL views |
| **Total Net Profit** | `$25,077,200.42` | `32.74%` Net Profit Margin (`Cost: $51,515,940.47`) |
| **Average Order Value (AOV)** | `$10,965.37` | Highest regional AOV in East (`$11,325.10`) |
| **Delivery SLA & Returns** | `5.65 Days` | `6,880` delivered (`105` pending); `12.54%` return rate; `3.09` avg rating |
| **Peak Month & Top SKU** | `2024-10` / `LED Monitor` | Oct 2024 Net Sales: `$3,857,735.51` \| LED Monitor: `$7,859,851.28` |

---

## Project Folder Structure

```text
Hospital_Admissions_Bed_Occupancy/
├── app/
│   ├── streamlit_app.py              # Interactive Streamlit portal + native Plotly view
│   └── streamlit_bundle.html         # Self-contained React+Vite retail web bundle
├── data/
│   ├── raw/                          # Original retail_customer_sales_dataset.csv (7,084 rows)
│   └── clean/                        # Conformed Star Schema CSVs + retail_warehouse.db
├── docs/
│   ├── ER_Diagram.png                # Relational Entity-Relationship diagram
│   ├── Star_Schema.png               # Dimensional BI Star Schema diagram
│   ├── Project_14_Executive_Report.pdf
│   └── Dataset_Proof_and_Metadata_Report.pdf
├── reports/
│   ├── charts/                       # 4 Matplotlib PNG visuals (Monthly, Region, SKUs, Category)
│   ├── sql_results/                  # Exported Q1-Q7 Oracle/SQLite analytical CSV outputs
│   ├── data_quality_report.csv       # 11-rule deterministic cleaning audit log
│   ├── kpis.json                     # Full KPI JSON baseline
│   └── test_results.csv              # 10-point automated Pytest verification report
├── sql/
│   ├── schema.sql                    # Oracle SQL Star Schema DDL (PK, FK, CHECK constraints)
│   ├── views.sql                     # 4 Oracle BI reporting views
│   ├── queries.sql                   # 7 analytical SQL queries (JOIN, GROUP BY, DENSE_RANK, LAG)
│   └── sqlite_mirror.sql             # SQLite local execution mirror DDL
├── src/
│   ├── 01_clean_data.py              # Cleaning, date normalization, deduplication & feature engineering
│   ├── 02_load_sql.py                # Star Schema loader & Q1-Q7 SQL CSV exporter
│   └── 03_analysis.py                # Python KPI calculator & Matplotlib chart generator
├── tests/
│   └── test_pipeline.py              # Pytest validation suite (8 test suites / 10 audit assertions)
└── web/                              # React 18 + Vite + Recharts + Lucide executive portal
```

---

## Quick Start & Reproducibility

1. **Create & activate Python virtual environment:**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Clean raw data & build Star Schema CSVs:**
   ```powershell
   python src/01_clean_data.py
   ```
3. **Load SQL Warehouse & export Q1-Q7 analytical CSVs:**
   ```powershell
   python src/02_load_sql.py
   ```
4. **Compute Python KPIs & generate charts:**
   ```powershell
   python src/03_analysis.py
   ```
5. **Run automated validation suite (`8/8 PASS`) & launch Streamlit:**
   ```powershell
   pytest tests/test_pipeline.py -v
   streamlit run app/streamlit_app.py
   ```
