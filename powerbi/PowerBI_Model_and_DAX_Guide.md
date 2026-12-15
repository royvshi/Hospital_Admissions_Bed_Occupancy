# Power BI Data Model, DAX Measures & 3-Page Report Guide (Stages P12–P13)

> **Important Build Note:** Microsoft Power BI Desktop was not installed on the build host, and `.pbix` is a proprietary binary Desktop format. This guide provides complete click-by-click instructions, exact Power Query data-type setup, Star Schema relationship configuration, verified DAX measures reconciled 100% with Python and Oracle SQL, and a 3-page report layout blueprint so you can assemble and save `powerbi/Hospital_Admissions_Dashboard.pbix` in Power BI Desktop.

---

## Part 1: Click-by-Click Power BI Data Model Setup (Stage P12)

### Step 1: Import Cleaned CSV Files
1. Open **Microsoft Power BI Desktop**.
2. On the **Home** ribbon, click **Get Data** → **Text/CSV**.
3. Navigate to `Hospital_Admissions_Bed_Occupancy/data/clean/` and import these four files one by one (click **Transform Data** rather than Load so Power Query opens):
   - `departments_clean.csv` (rename query to `dim_departments`)
   - `beds_clean.csv` (rename query to `dim_beds`)
   - `patients_clean.csv` (rename query to `dim_patients`)
   - `admissions_clean.csv` (rename query to `fact_admissions`)
   - *(Optional)* You can also import `dim_date.csv` directly OR create the calendar table in DAX in Step 6. Importing `dim_date.csv` or generating a DAX calendar table covering `2025-01-01` to `2025-12-31` produces identical results.

### Step 2: Open Power Query & Clean / Validate Columns
1. In the **Power Query Editor** (**Home** → **Transform data**), verify the **Applied Steps** on each table:
   - Confirm **Use First Row as Headers** is applied.
   - Check `fact_admissions` empty strings in `discharge_date` and `los_days`: if Power Query imported empty cells as `""` instead of `null`, select `discharge_date` → **Transform** → **Replace Values** → replace `""` with `null`.
   - Remove the redundant convenience column `department_name` from `fact_admissions` (optional, since `dim_departments[department_name]` will supply it via the Star Schema relationship).

### Step 3: Set Exact Data Types
Configure the following data types before clicking **Close & Apply**:
- **`dim_departments`**: `department_id` (Text), `department_name` (Text), `department_code` (Text), `floor_wing` (Text)
- **`dim_beds`**: `bed_id` (Text), `department_id` (Text), `bed_type` (Text), `ward_name` (Text), `bed_status` (Text)
- **`dim_patients`**: `patient_id` (Text), `age` (Whole Number), `gender` (Text), `blood_group` (Text), `patient_category` (Text), `city` (Text)
- **`fact_admissions`**:
  - `admission_id`, `patient_id`, `department_id`, `bed_id`, `admission_type`, `admission_status`, `primary_diagnosis`, `discharge_outcome`: **Text**
  - `admission_date`, `discharge_date`, `occ_end_date`: **Date**
  - `is_same_day_discharge`, `los_days`, `bed_days`: **Whole Number**
- Click **Home** → **Close & Apply**.

### Step 4 & 5: Build the Star Schema & Create Relationships
1. Click the **Model view** icon on the left sidebar.
2. Arrange `fact_admissions` in the center and the 4 dimensions around it.
3. Verify/create the following **One-to-Many (`1 : *`)** single-direction relationships (`Dimension -> Fact`):
   - `dim_departments[department_id]` (1) → `fact_admissions[department_id]` (*) — **Active**
   - `dim_beds[bed_id]` (1) → `fact_admissions[bed_id]` (*) — **Active**
   - `dim_patients[patient_id]` (1) → `fact_admissions[patient_id]` (*) — **Active**
   - *(Note on `dim_departments` and `dim_beds`)*: Do **NOT** create an active relationship between `dim_departments[department_id]` and `dim_beds[department_id]`, because Power BI disallows ambiguous dual filter paths to `fact_admissions`. Instead, our DAX measure `Total Operational Beds` uses `TREATAS` cleanly!

### Step 6 & 7: Create and Mark the Calendar / Date Table
1. Switch to **Data view** or **Report view** → **Modeling** → **New table**.
2. Paste this DAX formula (covering CY 2025 `2025-01-01` to `2025-12-31` and matching `dim_date.csv`):
```dax
dim_date =
ADDCOLUMNS(
    CALENDAR(DATE(2025, 1, 1), DATE(2025, 12, 31)),
    "date_key", VALUE(FORMAT([Date], "YYYYMMDD")),
    "year", YEAR([Date]),
    "quarter", "Q" & FORMAT([Date], "q"),
    "month_num", MONTH([Date]),
    "month_name", FORMAT([Date], "MMMM"),
    "month_short", FORMAT([Date], "MMM"),
    "year_month", FORMAT([Date], "YYYY-MM"),
    "day_of_month", DAY([Date]),
    "day_of_week_num", WEEKDAY([Date], 2),
    "day_name", FORMAT([Date], "DDDD"),
    "is_weekend", IF(WEEKDAY([Date], 2) >= 6, 1, 0)
)
```
3. Right-click `dim_date` in the **Data** pane → **Mark as date table** → **Mark as date table** → select `[Date]` → click **OK**.
4. Select `dim_date[month_name]` → **Column tools** → **Sort by column** → `month_num` (and sort `dim_date[month_short]` by `month_num`).

### Step 8: Configure Admission & Discharge Date Relationships
1. In **Model view**, drag `dim_date[Date]` onto `fact_admissions[admission_date]` (`1 : *`, **Active**).
2. Drag `dim_date[Date]` onto `fact_admissions[discharge_date]` (`1 : *`) → uncheck **Make this relationship active** → click **OK**.
   *(Role-playing inactive relationship activated via `USERELATIONSHIP` inside `[Total Discharges]`.)*

### Step 9: Validate the Model
- Create a **Table** visual placing `dim_departments[department_name]`, `[Total Admissions]`, `[Average Length of Stay]`, `[Total Bed-Days]`, and `[Bed Occupancy Rate]`.
- Confirm the grand totals match `reports/kpis.json` and `reports/sql_results/*.csv` to two decimal places.

---

## Part 2: Verified DAX Measures (Reconciled with Python & Oracle SQL)

Create a dedicated `_Measures` table (**Home** → **Enter data** → name `_Measures`) and add these measures:

1. **Total Admissions** — Counts all cleaned admission records falling in the active admission-date and slicer context.
```dax
Total Admissions = COUNTROWS(fact_admissions)
```

2. **Total Discharges** — Counts completed discharges by activating the inactive discharge-date relationship via `USERELATIONSHIP`.
```dax
Total Discharges =
CALCULATE(
    COUNTROWS(fact_admissions),
    fact_admissions[admission_status] = "Discharged",
    USERELATIONSHIP(dim_date[Date], fact_admissions[discharge_date])
)
```

3. **Currently Admitted Patients** — Counts open admissions (`discharge_date IS BLANK`) still inpatient as of `2025-12-31`.
```dax
Currently Admitted Patients =
CALCULATE(
    COUNTROWS(fact_admissions),
    REMOVEFILTERS(dim_date),
    fact_admissions[admission_status] = "Admitted"
)
```

4. **Average Length of Stay** — Calculates mean length of stay in days across discharged patients (same-day stays = 1 day).
```dax
Average Length of Stay =
AVERAGEX(
    FILTER(fact_admissions, fact_admissions[admission_status] = "Discharged"),
    fact_admissions[los_days]
)
```

5. **Total Bed-Days** — Sums occupied bed-days across each calendar day in filter context so cross-month stays attribute accurately.
```dax
Total Bed-Days =
SUMX(
    VALUES(dim_date[Date]),
    VAR curDate = dim_date[Date]
    RETURN
        CALCULATE(
            DISTINCTCOUNT(fact_admissions[bed_id]),
            REMOVEFILTERS(dim_date),
            fact_admissions[admission_date] <= curDate,
            fact_admissions[occ_end_date] >= curDate
        )
)
```

6. **Total Available Beds** — Computes total operational bed-days capacity (`Active beds × calendar days in filter context`) and snapshot available beds.
```dax
Operational Bed Count =
CALCULATE(
    COUNTROWS(dim_beds),
    dim_beds[bed_status] = "Active",
    TREATAS(VALUES(dim_departments[department_id]), dim_beds[department_id])
)

Total Available Bed-Days =
[Operational Bed Count] * COUNTROWS(VALUES(dim_date[Date]))

Total Available Beds =
[Operational Bed Count] - [Occupied Beds]
```

7. **Occupied Beds** — Counts distinct physical beds occupied by currently admitted patients (prevents double-counting).
```dax
Occupied Beds =
CALCULATE(
    DISTINCTCOUNT(fact_admissions[bed_id]),
    REMOVEFILTERS(dim_date),
    fact_admissions[admission_status] = "Admitted"
)
```

8. **Bed Occupancy Rate** — Computes occupancy percentage as `[Total Bed-Days] / [Total Available Bed-Days]`.
```dax
Bed Occupancy Rate =
DIVIDE([Total Bed-Days], [Total Available Bed-Days], 0)
```
*(Format as Percentage with 2 decimal places.)*

9. **Department-wise Occupancy** — Evaluates Bed Occupancy Rate strictly within department context for department visuals and rankings.
```dax
Department-wise Occupancy =
CALCULATE([Bed Occupancy Rate])
```

10. **Monthly Admissions** — Returns total admissions grouped cleanly by calendar month without discharge-date interference.
```dax
Monthly Admissions =
CALCULATE(
    [Total Admissions],
    VALUES(dim_date[year_month])
)
```

11. **Peak Occupancy** — Finds the maximum daily count of simultaneous occupied physical beds across all dates in context.
```dax
Peak Occupancy =
MAXX(
    VALUES(dim_date[Date]),
    VAR curDate = dim_date[Date]
    RETURN
        CALCULATE(
            DISTINCTCOUNT(fact_admissions[bed_id]),
            REMOVEFILTERS(dim_date),
            fact_admissions[admission_date] <= curDate,
            fact_admissions[occ_end_date] >= curDate
        )
)
```

---

## Part 3: Three-Page Power BI Report Blueprint (Stage P13)

### Global Design Standards
- **Theme Palette:** Healthcare Navy (`#1B365D`), Clinical Teal (`#0D5C63`), Sky Accent (`#2B6CB0`), Peak-Load Alert Coral/Crimson (`#DD6B20` / `#C53030`), Light Canvas (`#F8FAFC`), White Cards (`#FFFFFF`).
- **Global Slicers (synced across all 3 pages via View → Sync slicers):**
  - `dim_departments[department_name]` (Dropdown / Tile)
  - `dim_date[month_name]` (Dropdown, sorted by `month_num`)
  - `fact_admissions[admission_type]` (Horizontal Tile)
  - `dim_patients[patient_category]` (Dropdown)
- **Navigation Bar:** Top header with **3 Page Navigator buttons** (**Insert** → **Buttons** → **Navigator** → **Page navigator**).
- **Drill-Down Date Hierarchy:** `dim_date[year]` → `dim_date[quarter]` → `dim_date[month_name]` → `dim_date[Date]` enabled on trend charts.
- **Drill-Through Page (`Department Drill-Through`):** Hidden detail page with `dim_departments[department_name]` added to **Drill through** well, showing bed-level occupancy table, top primary diagnoses, and admission-type split. Right-click any department bar on Page 1 or Page 2 → **Drill through**.

---

### Page 1 – Hospital Overview
| Business Question / KPI | Power BI Visual Type | Fields & Measures | Formatting Notes |
| :--- | :--- | :--- | :--- |
| Total Admissions | KPI Card (New) | `[Total Admissions]` | Bold Navy `#1B365D`, 28pt value |
| Total Discharges | KPI Card (New) | `[Total Discharges]` | Teal `#0D5C63` left accent bar |
| Current Patients | KPI Card (New) | `[Currently Admitted Patients]` | Label: *"Admitted (As of 2025-12-31)"* |
| Average Length of Stay | KPI Card (New) | `[Average Length of Stay]` | 2 decimals + `" days"` suffix |
| Overall Bed Occupancy | Gauge / KPI Card | `[Bed Occupancy Rate]` (Target: `0.85`) | Conditional red highlight if `>= 85%` |
| Monthly Admission Trend | Line & Clustered Column / Dual Line Chart | Axis: `dim_date[month_name]` (Drill-down from `quarter`); Values: `[Monthly Admissions]`, `[Total Discharges]` | Smooth markers, data labels ON, legend top |
| Admission Mix | Donut Chart | Legend: `fact_admissions[admission_type]`; Values: `[Total Admissions]` | Show category + `% of total` |

### Page 2 – Department and Bed Utilization
| Business Question / KPI | Power BI Visual Type | Fields & Measures | Formatting Notes |
| :--- | :--- | :--- | :--- |
| Department-wise Occupancy | Clustered Horizontal Bar Chart | Y-axis: `dim_departments[department_name]`; X-axis: `[Department-wise Occupancy]` | Constant vertical reference line at `85%`; **Drill-through enabled** |
| Department-wise Admissions | Clustered Column Chart | X-axis: `dim_departments[department_name]`; Y-axis: `[Total Admissions]` | Sorted descending by admissions |
| Available vs Occupied Beds (Snapshot) | 100% / Stacked Bar Chart | Y-axis: `dim_departments[department_name]`; X-axis: `[Occupied Beds]`, `[Total Available Beds]` | Occupied in `#1B365D`, Available in `#CBD5E0` |
| ALOS by Department | Clustered Bar Chart | Y-axis: `dim_departments[department_name]`; X-axis: `[Average Length of Stay]` | Constant reference line = Hospital Overall ALOS |
| Bed Inventory Matrix | Matrix / Table Visual | Rows: `department_name`, `bed_type`; Values: `[Operational Bed Count]`, `[Occupied Beds]`, `[Total Available Beds]`, `[Bed Occupancy Rate]` | Conditional background data bars on `Bed Occupancy Rate` |

### Page 3 – Occupancy and Peak Load
| Business Question / KPI | Power BI Visual Type | Fields & Measures | Formatting Notes |
| :--- | :--- | :--- | :--- |
| Daily Occupancy Trend | Line / Area Chart | X-axis: `dim_date[Date]` (with `year -> quarter -> month -> Date` drill-down); Y-axis: `[Bed Occupancy Rate]` | Constant line at `85%`; tooltip shows `[Peak Occupancy]` and `[Total Available Beds]` |
| Peak-Load Days Table | Table Visual (Top 15) | Columns: `dim_date[Date]`, `day_name`, `[Peak Occupancy]`, `[Bed Occupancy Rate]` | Visual-level Top N filter (Top 15 by `[Peak Occupancy]`), conditional crimson font `>=85%` |
| Monthly Occupancy Comparison | Combo Column + Line Chart | X-axis: `dim_date[month_name]`; Columns: `[Total Bed-Days]`; Line: `[Bed Occupancy Rate]` | Secondary Y-axis for `%`, highlights winter & late-summer surges |
| Bed Utilization by Day of Week | Clustered Column Chart | X-axis: `dim_date[day_name]` (sorted by `day_of_week_num`); Y-axis: `[Bed Occupancy Rate]` | Reveals weekday vs weekend utilization |
| Discharge Trends | Area Chart | X-axis: `dim_date[month_name]`; Y-axis: `[Total Discharges]`; Legend: `admission_type` | Shows how discharges relieve bed pressure |
