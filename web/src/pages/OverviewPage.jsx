import React from 'react';
import { Activity, BedDouble, Calendar, Clock, Users, AlertTriangle } from 'lucide-react';
import KpiCard from '../components/KpiCard';

export default function OverviewPage({ kpis, onNavigate }) {
  const s = kpis.summary_kpis;
  const pk = kpis.peak_load_days;
  const topDept = kpis.department_wise_occupancy[0];

  return (
    <div>
      <div className="notice-banner">
        <AlertTriangle size={18} style={{ flexShrink: 0 }} />
        <div>
          <strong>Controlled Synthetic Dataset (Seed 42 | CY 2025):</strong> All 6,018 cleaned admissions, 82 physical beds (77 Active, 5 Maintenance), and 2,500 patient profiles are 100% synthetic records created for B.Tech 2nd-Year Data Analytics demonstration—zero real PII/PHI is used.
        </div>
      </div>

      <div className="grid-kpi">
        <KpiCard
          title="Total Admissions"
          value={s.total_admissions.toLocaleString()}
          subtitle={`${s.total_discharges.toLocaleString()} Discharged | ${s.currently_admitted_patients} Open`}
          icon={Users}
          accent="navy"
        />
        <KpiCard
          title="Average Length of Stay"
          value={`${s.average_length_of_stay_days} days`}
          subtitle={`${s.same_day_discharges} Same-day stays (1 bed-day)`}
          icon={Clock}
          accent="teal"
        />
        <KpiCard
          title="Bed Occupancy Rate"
          value={`${s.bed_occupancy_rate_pct}%`}
          subtitle={`${s.total_bed_days.toLocaleString()} / ${s.total_available_bed_days.toLocaleString()} bed-days`}
          icon={Activity}
          accent="blue"
        />
        <KpiCard
          title="Available Beds (Dec 31)"
          value={`${s.available_beds} / ${s.operational_beds}`}
          subtitle={`${s.occupied_beds_snapshot} Occupied (${s.snapshot_occupancy_pct}%)`}
          icon={BedDouble}
          accent="amber"
        />
        <KpiCard
          title="Peak-Load Days (≥85%)"
          value={`${pk.peak_load_days_ge_85_pct} days`}
          subtitle={`Max ${pk.peak_daily_bor_pct}% on ${pk.peak_date}`}
          icon={Calendar}
          accent="crimson"
        />
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Problem Statement (Stage P1)</h2>
              <p className="card-subtitle">Three-sentence executive problem definition</p>
            </div>
            <button type="button" className="btn btn-primary" onClick={() => onNavigate('dashboard')}>
              Open Live Dashboard
            </button>
          </div>
          <p style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.92rem', lineHeight: 1.65 }}>
            Hospitals frequently experience imbalances in bed allocation because patient admission volumes, department-level length of stay, and discharge patterns are tracked in fragmented records rather than a unified analytical system. Without accurate visibility into Average Length of Stay (ALOS), Bed Occupancy Rate (BOR), same-day discharges, open admissions, and peak-load periods, hospital administrators struggle to anticipate ward bottlenecks and allocate beds proactively. This project aims to design and build an end-to-end Hospital Admissions and Bed Occupancy Analytics solution using Python, Oracle SQL, Power BI, Excel, and Streamlit to transform raw admission logs into validated KPIs and interactive operational dashboards.
          </p>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Four Measurable Project Objectives</h2>
              <p className="card-subtitle">Core technical deliverables reconciled end-to-end</p>
            </div>
          </div>
          <ul style={{ margin: 0, paddingLeft: '1.2rem', color: 'var(--text-secondary)', fontSize: '0.89rem', lineHeight: 1.65 }}>
            <li><strong>Data Cleaning & Quality Auditing:</strong> Audit 100% of raw tables in Python without silent deletions; quarantine invalid dates/overlaps; manually verify 20 patient stays.</li>
            <li><strong>Oracle SQL Star Schema:</strong> Build 4 dimensions & 1 fact table with 7 analytical SQL queries (JOIN, GROUP BY, CASE, LAG) and 4 views matching Python outputs.</li>
            <li><strong>Standardized KPI Engine:</strong> Reconcile ALOS, BOR, bed-days, available beds, and peak-load days with 0.00% discrepancy across Python, SQL, Excel, and DAX.</li>
            <li><strong>Multi-Platform Dashboards:</strong> Deliver interactive React, Streamlit, Excel Pivot/Slicer, and 3-page Power BI dashboards.</li>
          </ul>
        </div>
      </div>

      <div className="card" style={{ marginBottom: '1.15rem' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Five Core Business Questions — Answered</h2>
            <p className="card-subtitle">Verified directly from cleaned CY 2025 hospital records</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Business Question</th>
                <th>Verified CY 2025 Answer</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>1</td>
                <td><strong>What is the Average Length of Stay (ALOS)?</strong></td>
                <td><strong>{s.average_length_of_stay_days} days</strong> across {s.total_discharges.toLocaleString()} completed stays (Emergency: 1.63d; ICU: 5.83d).</td>
              </tr>
              <tr>
                <td>2</td>
                <td><strong>What is the overall Bed Occupancy Rate (BOR)?</strong></td>
                <td><strong>{s.bed_occupancy_rate_pct}%</strong> ({s.total_bed_days.toLocaleString()} occupied bed-days / {s.total_available_bed_days.toLocaleString()} operational bed-days across 77 active beds).</td>
              </tr>
              <tr>
                <td>3</td>
                <td><strong>Which department has the highest bed occupancy?</strong></td>
                <td><strong>{topDept.department_name}</strong> leads at <strong>{topDept.bor_pct}%</strong> annual BOR, followed closely by General Medicine (79.28%).</td>
              </tr>
              <tr>
                <td>4</td>
                <td><strong>Which days or months experience peak hospital loads?</strong></td>
                <td><strong>December</strong> peaks at <strong>565</strong> admissions and <strong>80.60%</strong> BOR; <strong>{pk.peak_load_days_ge_85_pct} days</strong> hit ≥85%, peaking at <strong>{pk.peak_daily_bor_pct}%</strong> on <strong>{pk.peak_date}</strong>.</td>
              </tr>
              <tr>
                <td>5</td>
                <td><strong>How do admissions and discharges affect bed availability?</strong></td>
                <td>On 2025-12-31, <strong>{s.currently_admitted_patients}</strong> open patients occupy <strong>{s.occupied_beds_snapshot}</strong> active beds, leaving <strong>{s.available_beds}</strong> available beds (ICU & Cardiology at 100%).</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Stakeholders & Expected Business Value</h2>
            <p className="card-subtitle">Decision-makers served by this analytics solution</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Stakeholder Group</th>
                <th>Operational Role</th>
                <th>Business Value Delivered</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Hospital Director / COO</strong></td>
                <td>Executive Sponsor</td>
                <td>Monitors hospital-wide BOR thresholds, seasonal surge months, and expansion planning.</td>
              </tr>
              <tr>
                <td><strong>Bed Management & Nursing Leads</strong></td>
                <td>Daily Operations</td>
                <td>Tracks currently admitted patients, available beds, and days exceeding 85% safe capacity.</td>
              </tr>
              <tr>
                <td><strong>Department Heads</strong></td>
                <td>Clinical Managers</td>
                <td>Pinpoints wards with prolonged ALOS (ICU 5.83d, Cardiology 4.87d) to target discharge delays.</td>
              </tr>
              <tr>
                <td><strong>Admissions & Discharge Desk</strong></td>
                <td>Data Stewards</td>
                <td>Eliminates duplicate encounters, overlapping bed assignments, and inconsistent department labels.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
