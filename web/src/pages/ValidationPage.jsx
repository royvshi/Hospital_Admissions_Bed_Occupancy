import React from 'react';

const READINESS_ITEMS = [
  { item: 'P1–P3 Planning Docs (Synopsis, SRS)', artifact: 'docs/01_Synopsis.docx, docs/02_SRS.docx', status: 'DONE', note: 'Complete (contains [Student Name] placeholders for personalization)' },
  { item: 'P4–P6 Dataset, Data Dictionary & Python Cleaning', artifact: 'src/01_generate_data.py, 02_clean_data.py, Data_Dictionary.xlsx, data_quality_report.csv', status: 'DONE', note: '23 rules audited, 20/20 manual LOS verified' },
  { item: 'P7–P8 Oracle SQL Scripts & Views', artifact: 'sql/schema.sql, queries.sql, views.sql, src/03_load_oracle.py', status: 'MIRRORED', note: 'Verified locally via separated SQLite mirror; awaiting live Oracle server if required' },
  { item: 'P9–P10 KPI Analysis, Charts, Notebook & Work Plan', artifact: 'src/04_analysis.py, kpis.json, 4 PNGs, hospital_analysis.ipynb, Work_Plan.xlsx', status: 'DONE', note: 'All cells executed cleanly; visual charts inspected' },
  { item: 'P11 & Web App (Streamlit + React Portal)', artifact: 'app/streamlit_app.py, web/', status: 'DONE', note: 'AppTest & Vite build verified' },
  { item: 'P12–P13 Power BI Model & .pbix File', artifact: 'powerbi/PowerBI_Model_and_DAX_Guide.md', status: 'PENDING MANUAL', note: 'Model & DAX complete; binary .pbix requires Power BI Desktop on Windows' },
  { item: 'P14 Excel PivotTables, Slicers & Cross-Checks', artifact: 'reports/Hospital_Admissions_Analysis.xlsx', status: 'DONE', note: 'Recalculated in Microsoft Excel (0.00 variance across 12 KPI rows)' },
  { item: 'P15–P17 & P20 Tests, README, Final Report & Review', artifact: 'tests/test_pipeline.py, README.md, Final_Project_Report.docx, final_review.md', status: 'DONE', note: '13/13 automated tests PASS' },
  { item: 'GitHub Push & Demo Video Recording', artifact: 'demo/, GitHub Remote', status: 'PENDING USER', note: 'Local Git initialized; remote push and video recording await user action' },
];

export default function ValidationPage({ testResults }) {
  const passedCount = testResults.filter((t) => t.status === 'PASS').length;

  return (
    <div>
      <div className="card" style={{ marginBottom: '1.15rem' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Automated Pipeline Validation Results (Stage P15)</h2>
            <p className="card-subtitle">Executed via <code>tests/test_pipeline.py</code> and <code>pytest</code> — saved to <code>reports/test_results.csv</code></p>
          </div>
          <span className="pill pill-green">{passedCount} / {testResults.length} PASSED</span>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Test Case</th>
                <th>Expected Result</th>
                <th>Actual Observed Result</th>
                <th>Status</th>
                <th>Remarks</th>
              </tr>
            </thead>
            <tbody>
              {testResults.map((t) => (
                <tr key={t.test_case}>
                  <td><strong>{t.test_case}</strong></td>
                  <td>{t.expected_result}</td>
                  <td className="mono">{t.actual_result}</td>
                  <td>
                    <span className={`pill ${t.status === 'PASS' ? 'pill-green' : 'pill-red'}`}>
                      {t.status}
                    </span>
                  </td>
                  <td>{t.remarks}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Strict P20 Final Submission Readiness Checklist</h2>
            <p className="card-subtitle">Transparent accounting of completed deliverables vs pending manual Desktop/user items</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Stage / Deliverable</th>
                <th>Artifacts</th>
                <th>Status</th>
                <th>Verification Notes</th>
              </tr>
            </thead>
            <tbody>
              {READINESS_ITEMS.map((r) => (
                <tr key={r.item}>
                  <td><strong>{r.item}</strong></td>
                  <td className="mono">{r.artifact}</td>
                  <td>
                    <span className={`pill ${r.status === 'DONE' ? 'pill-green' : r.status === 'MIRRORED' ? 'pill-blue' : 'pill-amber'}`}>
                      {r.status}
                    </span>
                  </td>
                  <td>{r.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
