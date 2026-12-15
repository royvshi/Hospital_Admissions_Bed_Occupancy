import React, { useState } from 'react';

const PUBLIC_DATASETS = [
  {
    name: 'Healthcare Dataset (Kaggle)',
    source: 'Kaggle (prasad22/healthcare-dataset)',
    license: 'CC0: Public Domain',
    records: '10,000 rows',
    gaps: 'Missing department master, physical bed_id inventory, operational bed denominator, and open admissions.',
  },
  {
    name: 'MIMIC-IV (hosp/admissions)',
    source: 'MIT LCP / PhysioNet',
    license: 'PhysioNet Credentialed Health Data License 1.5.0',
    records: '~299,712 patients; ~431,231 admissions',
    gaps: 'Credentialed access prohibits raw redistribution; dates are randomly shifted; lacks hospital-wide ward capacity.',
  },
  {
    name: 'NY SPARCS Inpatient Discharges',
    source: 'New York State Dept. of Health (health.data.ny.gov)',
    license: 'Health Data NY Open Data Terms',
    records: '~2.1M–2.3M rows/year',
    gaps: 'HIPAA Safe Harbor redacts exact admission/discharge dates to year only; lacks patient_id and bed_id.',
  },
];

export default function DataQualityPage({ dqReport, overlapAudit, manualVerify }) {
  const [tab, setTab] = useState('dq');

  return (
    <div>
      <div className="card" style={{ marginBottom: '1.15rem' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Stage P4: Public Hospital Datasets Evaluated</h2>
            <p className="card-subtitle">Verified gaps explaining why a controlled synthetic multi-table dataset (seed 42) was built</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Dataset Name</th>
                <th>Original Source</th>
                <th>License</th>
                <th>Verified Records</th>
                <th>Identified Gaps for Project #14</th>
              </tr>
            </thead>
            <tbody>
              {PUBLIC_DATASETS.map((ds) => (
                <tr key={ds.name}>
                  <td><strong>{ds.name}</strong></td>
                  <td>{ds.source}</td>
                  <td>{ds.license}</td>
                  <td>{ds.records}</td>
                  <td>{ds.gaps}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="tabs-row">
        <button type="button" className={`tab-btn ${tab === 'dq' ? 'active' : ''}`} onClick={() => setTab('dq')}>
          Data Quality Audit Log ({dqReport.length} Rules)
        </button>
        <button type="button" className={`tab-btn ${tab === 'overlaps' ? 'active' : ''}`} onClick={() => setTab('overlaps')}>
          Overlap Audit Log ({overlapAudit.length} Events)
        </button>
        <button type="button" className={`tab-btn ${tab === 'manual' ? 'active' : ''}`} onClick={() => setTab('manual')}>
          20-Patient Manual LOS Check ({manualVerify.length} Rows)
        </button>
      </div>

      {tab === 'dq' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Python Cleaning & Quality Audit Log (`reports/data_quality_report.csv`)</h2>
              <p className="card-subtitle">Zero silent deletions: anomalies are logged and quarantined in `data/clean/quarantined_*.csv`</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Table</th>
                  <th>Issue Detected</th>
                  <th>Rule Applied</th>
                  <th className="num">Rows</th>
                  <th>Severity</th>
                  <th>Treatment</th>
                </tr>
              </thead>
              <tbody>
                {dqReport.map((r, i) => (
                  <tr key={i}>
                    <td className="mono">{r.table_name}</td>
                    <td><strong>{r.issue}</strong></td>
                    <td>{r.rule_applied}</td>
                    <td className="num">{r.rows_affected}</td>
                    <td>
                      <span className={`pill ${r.severity === 'CRITICAL' ? 'pill-red' : r.severity === 'HIGH' ? 'pill-amber' : r.severity === 'MEDIUM' ? 'pill-blue' : 'pill-teal'}`}>
                        {r.severity}
                      </span>
                    </td>
                    <td>{r.treatment}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'overlaps' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Physical Bed & Patient Stay Overlap Audit (`data/clean/overlap_audit.csv`)</h2>
              <p className="card-subtitle">6 physical bed double-bookings and 4 concurrent patient stays isolated and quarantined</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Overlap Type</th>
                  <th>Conflicting ID</th>
                  <th>Kept Primary ID</th>
                  <th>Bed ID</th>
                  <th>Patient ID</th>
                  <th>Conflict Window</th>
                  <th>Resolution</th>
                </tr>
              </thead>
              <tbody>
                {overlapAudit.map((r, i) => (
                  <tr key={i}>
                    <td>
                      <span className={`pill ${r.overlap_type === 'BED_OVERLAP' ? 'pill-red' : 'pill-amber'}`}>
                        {r.overlap_type}
                      </span>
                    </td>
                    <td className="mono">{r.conflicting_admission_id}</td>
                    <td className="mono">{r.kept_admission_id}</td>
                    <td className="mono">{r.bed_id}</td>
                    <td className="mono">{r.patient_id}</td>
                    <td className="mono">{r.conflicting_start} .. {r.conflicting_occ_end} (prior ≤ {r.prior_occ_end})</td>
                    <td>{r.resolution}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'manual' && (
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">20-Patient Manual LOS Verification (`manual_los_verification_20_patients.csv`)</h2>
              <p className="card-subtitle">Independently verifying 12 multi-day stays, 4 same-day discharges, and 4 open admissions</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Admission ID</th>
                  <th>Department</th>
                  <th>Admit Date</th>
                  <th>Discharge Date</th>
                  <th>Status</th>
                  <th className="num">Script LOS</th>
                  <th className="num">Manual LOS</th>
                  <th className="num">Bed-Days</th>
                  <th>Formula Verification</th>
                  <th>Result</th>
                </tr>
              </thead>
              <tbody>
                {manualVerify.map((r) => (
                  <tr key={r.admission_id}>
                    <td className="mono">{r.admission_id}</td>
                    <td>{r.department_name}</td>
                    <td className="mono">{r.admission_date}</td>
                    <td className="mono">{r.discharge_date || 'NULL'}</td>
                    <td>{r.admission_status}</td>
                    <td className="num">{r.script_los_days || 'NULL'}</td>
                    <td className="num">{r.manual_expected_los_days || 'NULL'}</td>
                    <td className="num">{r.script_bed_days}</td>
                    <td>{r.verification_formula}</td>
                    <td><span className="pill pill-green">{r.match_status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
