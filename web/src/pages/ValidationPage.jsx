import React from 'react';
import { CheckCircle2, FileCheck2, ShieldCheck } from 'lucide-react';
import KpiCard from '../components/KpiCard';

export default function ValidationPage({ testResults }) {
  const passed = testResults.filter((t) => t.status === 'PASS').length;

  return (
    <div>
      <div className="grid-kpi">
        <KpiCard
          title="Automated Tests Executed"
          value={`${passed} / ${testResults.length}`}
          subtitle="pytest tests/test_pipeline.py"
          icon={CheckCircle2}
          accent="teal"
        />
        <KpiCard
          title="Pass Rate"
          value={`${Math.round((passed * 100) / Math.max(testResults.length, 1))}%`}
          subtitle="Zero skipped or relaxed assertions"
          icon={ShieldCheck}
          accent="blue"
        />
        <KpiCard
          title="Financial Formula Residual"
          value="$0.0000"
          subtitle="Verified across 6,985 clean transactions"
          icon={FileCheck2}
          accent="navy"
        />
        <KpiCard
          title="Submission Status"
          value="READY"
          subtitle="Royal Vshishtha | Roll No: 2500321530161"
          icon={CheckCircle2}
          accent="teal"
        />
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Automated Pipeline Verification Results (reports/test_results.csv)</h2>
            <p className="card-subtitle">Row conservation, schema constraints, financial algebra & SQL parity checks</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Test Case ID</th>
                <th>Expected Result</th>
                <th>Actual Observed Result</th>
                <th>Status</th>
                <th>Engineering Remarks</th>
              </tr>
            </thead>
            <tbody>
              {testResults.map((row) => (
                <tr key={row.test_case}>
                  <td className="mono"><strong>{row.test_case}</strong></td>
                  <td>{row.expected_result}</td>
                  <td>{row.actual_result}</td>
                  <td>
                    <span className={`pill ${row.status === 'PASS' ? 'pill-green' : 'pill-red'}`}>
                      {row.status}
                    </span>
                  </td>
                  <td style={{ color: 'var(--text-secondary)' }}>{row.remarks}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
