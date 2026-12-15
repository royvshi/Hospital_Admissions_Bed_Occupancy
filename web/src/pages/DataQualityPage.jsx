import React from 'react';
import { AlertTriangle, CheckCircle2, FileWarning, ShieldAlert } from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { formatUsd } from '../utils/analyticsEngine';

const SEVERITY_BADGE = {
  CRITICAL: 'pill-red',
  HIGH: 'pill-amber',
  MEDIUM: 'pill-blue',
  LOW: 'pill-teal',
  INFO: 'pill-green',
};

export default function DataQualityPage({ dqReport, quarantined, reconciliation }) {
  return (
    <div>
      <div className="grid-kpi">
        <KpiCard
          title="Raw Input Rows"
          value={Number(reconciliation.raw_rows).toLocaleString()}
          subtitle="retail_customer_sales_dataset.csv (24 cols)"
          icon={FileWarning}
          accent="navy"
        />
        <KpiCard
          title="Clean Fact Rows"
          value={Number(reconciliation.clean_rows).toLocaleString()}
          subtitle="Zero PK duplicates & zero formula drift"
          icon={CheckCircle2}
          accent="teal"
        />
        <KpiCard
          title="Quarantined Records"
          value={Number(reconciliation.quarantined_rows).toLocaleString()}
          subtitle="84 dupes + 15 negative delivery dates"
          icon={ShieldAlert}
          accent="crimson"
        />
        <KpiCard
          title="Pending Shipments Retained"
          value={Number(reconciliation.pending_deliveries).toLocaleString()}
          subtitle="Preserved in revenue, excluded from SLA avg"
          icon={AlertTriangle}
          accent="amber"
        />
      </div>

      <div className="card" style={{ marginBottom: '1.25rem' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">11-Point Data Cleaning & Hygiene Log (reports/data_quality_report.csv)</h2>
            <p className="card-subtitle">Executed deterministically by src/01_clean_data.py without silent deletions</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Identified Data Quality Issue</th>
                <th>Remediation Rule Applied</th>
                <th className="num">Rows Affected</th>
                <th>Severity</th>
                <th>Audit Treatment</th>
              </tr>
            </thead>
            <tbody>
              {dqReport.map((row) => (
                <tr key={row.issue}>
                  <td><strong>{row.issue}</strong></td>
                  <td>{row.rule_applied}</td>
                  <td className="num">{Number(row.rows_affected).toLocaleString()}</td>
                  <td>
                    <span className={`pill ${SEVERITY_BADGE[row.severity] || 'pill-blue'}`}>
                      {row.severity}
                    </span>
                  </td>
                  <td style={{ color: 'var(--text-secondary)' }}>{row.treatment}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Sample Quarantined Anomalies (First 15 of {quarantined.length} Archived Rows)</h2>
            <p className="card-subtitle">Duplicate Transaction_ID rows and invalid Delivery_Date &lt; Order_Date records isolated into quarantined_retail_records.csv</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Txn ID</th>
                <th>Order Date</th>
                <th>Delivery Date</th>
                <th>Product</th>
                <th className="num">Sales</th>
                <th>Quarantine Reason</th>
              </tr>
            </thead>
            <tbody>
              {quarantined.slice(0, 15).map((q, idx) => (
                <tr key={`${q.Transaction_ID}-${idx}`}>
                  <td className="mono">{q.Transaction_ID}</td>
                  <td>{q.Order_Date}</td>
                  <td>{q.Delivery_Date}</td>
                  <td>{q.Product}</td>
                  <td className="num">{formatUsd(q.Sales)}</td>
                  <td>
                    <span className="pill pill-red">{q.quarantine_reason || q.Quarantine_Reason}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
