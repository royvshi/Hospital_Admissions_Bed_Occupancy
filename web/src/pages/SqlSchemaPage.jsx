import React, { useState } from 'react';
import CodeBlock from '../components/CodeBlock';
import { assetUrl } from '../utils/assets';

const ORACLE_QUERIES_META = [
  {
    id: 'q1',
    title: 'Query 1: Total Hospital Admissions & Breakdown',
    oracleSyntax: 'COUNT(*), SUM(CASE WHEN ... END)',
    csvFile: 'q1_total_admissions.csv',
    sql: `SELECT
    COUNT(*) AS total_admissions,
    SUM(CASE WHEN admission_status = 'Discharged' THEN 1 ELSE 0 END) AS total_discharges,
    SUM(CASE WHEN admission_status = 'Admitted' THEN 1 ELSE 0 END) AS currently_admitted,
    SUM(CASE WHEN is_same_day_discharge = 1 THEN 1 ELSE 0 END) AS same_day_discharges,
    SUM(CASE WHEN admission_type = 'Emergency' THEN 1 ELSE 0 END) AS emergency_admissions,
    SUM(CASE WHEN admission_type = 'Elective' THEN 1 ELSE 0 END) AS elective_admissions,
    SUM(CASE WHEN admission_type = 'Urgent' THEN 1 ELSE 0 END) AS urgent_admissions,
    SUM(CASE WHEN admission_type = 'Referral' THEN 1 ELSE 0 END) AS referral_admissions,
    SUM(bed_days) AS total_occupied_bed_days
FROM fact_admissions;`,
  },
  {
    id: 'q2',
    title: 'Query 2: Average Length of Stay (ALOS) Overall & by Department',
    oracleSyntax: 'JOIN, GROUP BY ROLLUP, NVL, CASE date subtraction',
    csvFile: 'q2_average_length_of_stay.csv',
    sql: `SELECT
    NVL(d.department_name, 'ALL DEPARTMENTS') AS department_name,
    COUNT(CASE WHEN f.discharge_date IS NOT NULL THEN 1 END) AS completed_admissions,
    SUM(CASE WHEN f.is_same_day_discharge = 1 THEN 1 ELSE 0 END) AS same_day_discharges,
    ROUND(AVG(CASE
        WHEN f.discharge_date IS NULL THEN NULL
        WHEN f.discharge_date = f.admission_date THEN 1
        ELSE (f.discharge_date - f.admission_date)
    END), 2) AS avg_length_of_stay_days,
    MIN(CASE WHEN f.discharge_date = f.admission_date THEN 1 ELSE (f.discharge_date - f.admission_date) END) AS min_los_days,
    MAX(CASE WHEN f.discharge_date = f.admission_date THEN 1 ELSE (f.discharge_date - f.admission_date) END) AS max_los_days
FROM fact_admissions f
JOIN dim_departments d ON f.department_id = d.department_id
GROUP BY ROLLUP (d.department_name)
ORDER BY CASE WHEN d.department_name IS NULL THEN 1 ELSE 0 END, avg_length_of_stay_days DESC;`,
  },
  {
    id: 'q3',
    title: 'Query 3: Department-Wise Bed Occupancy Rate (BOR)',
    oracleSyntax: 'CTEs (WITH), DATE literal subtraction, NULLIF',
    csvFile: 'q3_department_bed_occupancy.csv',
    sql: `WITH dept_capacity AS (
    SELECT d.department_id, d.department_name,
           COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) AS operational_beds,
           COUNT(CASE WHEN b.bed_status = 'Maintenance' THEN 1 END) AS maintenance_beds,
           COUNT(CASE WHEN b.bed_status = 'Active' THEN 1 END) * 365 AS available_bed_days
    FROM dim_departments d JOIN dim_beds b ON d.department_id = b.department_id
    GROUP BY d.department_id, d.department_name
),
dept_usage AS (
    SELECT department_id, COUNT(*) AS total_admissions,
           SUM(CASE
               WHEN discharge_date IS NULL THEN (DATE '2025-12-31' - admission_date) + 1
               WHEN discharge_date = admission_date THEN 1
               ELSE (discharge_date - admission_date)
           END) AS occupied_bed_days
    FROM fact_admissions GROUP BY department_id
)
SELECT c.department_id, c.department_name, c.operational_beds, c.maintenance_beds,
       u.total_admissions, u.occupied_bed_days, c.available_bed_days,
       ROUND((u.occupied_bed_days / NULLIF(c.available_bed_days, 0)) * 100, 2) AS bed_occupancy_rate_pct
FROM dept_capacity c JOIN dept_usage u ON c.department_id = u.department_id
ORDER BY bed_occupancy_rate_pct DESC;`,
  },
  {
    id: 'q4',
    title: 'Query 4: Monthly Admissions, Discharges & BOR Trend',
    oracleSyntax: 'TO_CHAR(date, YYYY-MM), DIM_DATE BETWEEN join, CROSS JOIN',
    csvFile: 'q4_monthly_admissions_discharges.csv',
    sql: `WITH monthly_bed_days AS (
    SELECT dt.year_month, dt.month_num, dt.month_name,
           COUNT(DISTINCT dt.full_date) AS days_in_month,
           COUNT(f.admission_id) AS occupied_bed_days
    FROM dim_date dt
    LEFT JOIN fact_admissions f ON dt.full_date BETWEEN f.admission_date AND f.occ_end_date
    GROUP BY dt.year_month, dt.month_num, dt.month_name
)
-- Combined with monthly_admits & monthly_discharges CTEs
SELECT mb.year_month, mb.month_name, mb.days_in_month,
       NVL(ma.monthly_admissions, 0) AS monthly_admissions,
       NVL(md.monthly_discharges, 0) AS monthly_discharges,
       NVL(ma.monthly_admissions, 0) - NVL(md.monthly_discharges, 0) AS net_patient_flow,
       mb.occupied_bed_days, mb.days_in_month * ac.operational_beds AS available_bed_days,
       ROUND((mb.occupied_bed_days / NULLIF(mb.days_in_month * ac.operational_beds, 0)) * 100, 2) AS monthly_bor_pct
FROM monthly_bed_days mb CROSS JOIN active_cap ac ... ORDER BY mb.month_num;`,
  },
  {
    id: 'q5',
    title: 'Query 5: Daily Bed Occupancy & Peak-Load Days',
    oracleSyntax: 'COUNT(DISTINCT bed_id), CASE load classification',
    csvFile: 'q5_daily_occupancy_peak_load.csv',
    sql: `SELECT TO_CHAR(d.full_date, 'YYYY-MM-DD') AS calendar_date,
       d.year_month, d.day_name, d.occupied_beds,
       ac.operational_beds - d.occupied_beds AS available_beds,
       ac.operational_beds,
       ROUND((d.occupied_beds / ac.operational_beds) * 100, 2) AS daily_bor_pct,
       CASE
           WHEN (d.occupied_beds / ac.operational_beds) * 100 >= 85 THEN 'Peak Load (>=85%)'
           WHEN (d.occupied_beds / ac.operational_beds) * 100 >= 75 THEN 'High Load (75-84.9%)'
           ELSE 'Normal (<75%)'
       END AS load_category
FROM daily_occ d CROSS JOIN active_cap ac
ORDER BY d.occupied_beds DESC, d.full_date ASC;`,
  },
  {
    id: 'q6',
    title: 'Query 6: Currently Admitted Patients & Bed Availability Snapshot',
    oracleSyntax: 'NVL, COUNT(DISTINCT bed_id), LEFT JOIN open stays',
    csvFile: 'q6_current_patients_bed_availability.csv',
    sql: `SELECT db.department_id, db.department_name, db.total_physical_beds,
       db.operational_beds, db.maintenance_beds,
       NVL(os.currently_admitted_patients, 0) AS currently_admitted_patients,
       NVL(os.occupied_beds, 0) AS occupied_beds,
       db.operational_beds - NVL(os.occupied_beds, 0) AS available_beds,
       ROUND((NVL(os.occupied_beds, 0) / NULLIF(db.operational_beds, 0)) * 100, 2) AS snapshot_occupancy_pct
FROM dept_beds db
LEFT JOIN open_stays os ON db.department_id = os.department_id
ORDER BY snapshot_occupancy_pct DESC;`,
  },
  {
    id: 'q7',
    title: 'Query 7: Month-over-Month Changes Using LAG()',
    oracleSyntax: 'Oracle Analytic Window Function LAG() OVER (ORDER BY month_num)',
    csvFile: 'q7_mom_changes_lag.csv',
    sql: `SELECT year_month, month_name, total_admissions,
       LAG(total_admissions) OVER (ORDER BY month_num) AS prev_month_admissions,
       total_admissions - LAG(total_admissions) OVER (ORDER BY month_num) AS mom_admission_diff,
       ROUND(((total_admissions - LAG(total_admissions) OVER (ORDER BY month_num))
             / NULLIF(LAG(total_admissions) OVER (ORDER BY month_num), 0)) * 100, 2) AS mom_admission_pct_change,
       monthly_bor_pct,
       LAG(monthly_bor_pct) OVER (ORDER BY month_num) AS prev_month_bor_pct,
       ROUND(monthly_bor_pct - LAG(monthly_bor_pct) OVER (ORDER BY month_num), 2) AS mom_bor_point_change
FROM monthly_bor
ORDER BY month_num;`,
  },
];

export default function SqlSchemaPage({ sqlResults }) {
  const [selectedQ, setSelectedQ] = useState('q1');
  const activeMeta = ORACLE_QUERIES_META.find((q) => q.id === selectedQ) || ORACLE_QUERIES_META[0];
  const rows = sqlResults[activeMeta.csvFile] || [];
  const previewRows = rows.slice(0, 15);
  const cols = previewRows.length > 0 ? Object.keys(previewRows[0]) : [];

  return (
    <div>
      <div className="notice-banner">
        <div>
          <strong>Oracle SQL Primary + SQLite Mirror Verification:</strong> Primary scripts reside in <code>sql/schema.sql</code>, <code>sql/queries.sql</code>, and <code>sql/views.sql</code> using Oracle 19c+ syntax. Because no local Oracle DB server is running on this machine, <code>src/03_load_oracle.py</code> executed the separated SQLite mirror (<code>sql/sqlite_mirror.sql</code>) to produce these verified CSV results.
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Entity-Relationship Diagram (3NF)</h2>
              <p className="card-subtitle">Normalized tables with PK, FK, and CHECK constraints</p>
            </div>
          </div>
          <img src={assetUrl('/assets/ER_Diagram.png')} alt="ER Diagram" className="img-frame" />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Star Schema Architecture</h2>
              <p className="card-subtitle">FACT_ADMISSIONS linked to 4 conformed dimensions</p>
            </div>
          </div>
          <img src={assetUrl('/assets/Star_Schema.png')} alt="Star Schema" className="img-frame" />
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Seven Analytical Oracle SQL Queries & Live Outputs (Stage P8)</h2>
            <p className="card-subtitle">Select a query to inspect Oracle SQL logic and actual exported CSV rows</p>
          </div>
        </div>

        <div className="tabs-row">
          {ORACLE_QUERIES_META.map((q) => (
            <button
              key={q.id}
              type="button"
              className={`tab-btn ${selectedQ === q.id ? 'active' : ''}`}
              onClick={() => setSelectedQ(q.id)}
            >
              {q.id.toUpperCase()}
            </button>
          ))}
        </div>

        <div style={{ marginBottom: '0.9rem' }}>
          <h3 style={{ margin: '0 0 0.25rem', fontSize: '1rem', color: 'var(--navy)' }}>{activeMeta.title}</h3>
          <p style={{ margin: '0 0 0.65rem', fontSize: '0.82rem', color: 'var(--text-muted)' }}>
            <strong>Key SQL Features:</strong> {activeMeta.oracleSyntax} | <strong>Output CSV:</strong> <code>reports/sql_results/{activeMeta.csvFile}</code> ({rows.length} rows)
          </p>
          <CodeBlock title={`Oracle SQL — ${activeMeta.id.toUpperCase()}`} language="sql" code={activeMeta.sql} />
        </div>

        <div className="table-wrap" style={{ maxHeight: 340 }}>
          <table className="data-table">
            <thead>
              <tr>
                {cols.map((c) => (
                  <th key={c}>{c}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {previewRows.map((r, i) => (
                <tr key={i}>
                  {cols.map((c) => (
                    <td key={c} className="mono">{r[c]}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
