import React, { useEffect, useState } from 'react';
import Sidebar from './components/Sidebar';
import OverviewPage from './pages/OverviewPage';
import DashboardPage from './pages/DashboardPage';
import DataQualityPage from './pages/DataQualityPage';
import SqlSchemaPage from './pages/SqlSchemaPage';
import BiToolsPage from './pages/BiToolsPage';
import ValidationPage from './pages/ValidationPage';
import { fetchCsv } from './utils/csvParser';

const PAGE_TITLES = {
  overview: ['Hospital Admissions & Bed Occupancy Dashboard', 'Project No. 14 | Executive Overview, Problem Definition & Business Answers'],
  dashboard: ['Interactive Bed Occupancy & Admissions Dashboard', 'Live Department, Month, Admission Type, and Patient Category Filtering'],
  data: ['Data Audit, Cleaning & Manual Verification', 'Public Dataset Gap Analysis, 23 Quality Rules & 20-Patient Manual Check'],
  sql: ['Oracle SQL Star Schema & Analytical Queries', 'ER/Star Architecture Diagrams and 7 Reconciled SQL Query Results'],
  bi: ['Power BI DAX, Excel Reconciliation & Python Charts', 'Publication-Ready Charts, Copyable DAX Measures & Formula Cross-Checks'],
  validation: ['Automated Test Suite & P20 Submission Review', '13-Point Pipeline Validation and Strict Readiness Audit'],
};

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [bundle, setBundle] = useState(null);

  useEffect(() => {
    let cancelled = false;

    async function loadAll() {
      try {
        const [
          kpisRes,
          departments,
          beds,
          patients,
          dimDate,
          admissions,
          dqReport,
          overlapAudit,
          manualVerify,
          testResults,
          q1, q2, q3, q4, q5, q6, q7,
        ] = await Promise.all([
          fetch('/data/kpis.json').then((r) => {
            if (!r.ok) throw new Error('Failed to load kpis.json');
            return r.json();
          }),
          fetchCsv('/data/departments_clean.csv'),
          fetchCsv('/data/beds_clean.csv'),
          fetchCsv('/data/patients_clean.csv'),
          fetchCsv('/data/dim_date.csv'),
          fetchCsv('/data/admissions_clean.csv'),
          fetchCsv('/data/data_quality_report.csv'),
          fetchCsv('/data/overlap_audit.csv'),
          fetchCsv('/data/manual_los_verification_20_patients.csv'),
          fetchCsv('/data/test_results.csv'),
          fetchCsv('/data/sql_results/q1_total_admissions.csv'),
          fetchCsv('/data/sql_results/q2_average_length_of_stay.csv'),
          fetchCsv('/data/sql_results/q3_department_bed_occupancy.csv'),
          fetchCsv('/data/sql_results/q4_monthly_admissions_discharges.csv'),
          fetchCsv('/data/sql_results/q5_daily_occupancy_peak_load.csv'),
          fetchCsv('/data/sql_results/q6_current_patients_bed_availability.csv'),
          fetchCsv('/data/sql_results/q7_mom_changes_lag.csv'),
        ]);

        if (!cancelled) {
          setBundle({
            kpis: kpisRes,
            dataset: { departments, beds, patients, dimDate, admissions },
            dqReport,
            overlapAudit,
            manualVerify,
            testResults,
            sqlResults: {
              'q1_total_admissions.csv': q1,
              'q2_average_length_of_stay.csv': q2,
              'q3_department_bed_occupancy.csv': q3,
              'q4_monthly_admissions_discharges.csv': q4,
              'q5_daily_occupancy_peak_load.csv': q5,
              'q6_current_patients_bed_availability.csv': q6,
              'q7_mom_changes_lag.csv': q7,
            },
          });
          setLoading(false);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : String(err));
          setLoading(false);
        }
      }
    }

    loadAll();
    return () => {
      cancelled = true;
    };
  }, []);

  const [title, subtitle] = PAGE_TITLES[activePage] || PAGE_TITLES.overview;

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        summaryKpis={bundle?.kpis?.summary_kpis}
      />

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">
            <h1>{title}</h1>
            <p>{subtitle}</p>
          </div>
          <div className="status-pills">
            <span className="pill pill-amber">Synthetic Data (Seed 42)</span>
            <span className="pill pill-teal">CY 2025 (365 Days)</span>
            {bundle && (
              <span className="pill pill-green">
                Tests: {bundle.testResults.filter((t) => t.status === 'PASS').length}/{bundle.testResults.length} PASS
              </span>
            )}
          </div>
        </header>

        <main className="page-content">
          {loading && (
            <div className="card">
              <p style={{ margin: 0 }}>Loading verified CY 2025 hospital analytics dataset...</p>
            </div>
          )}
          {error && (
            <div className="card" style={{ borderColor: 'var(--crimson)', color: 'var(--crimson)' }}>
              <strong>Failed to load analytics data:</strong> {error}
            </div>
          )}
          {!loading && !error && bundle && (
            <>
              {activePage === 'overview' && (
                <OverviewPage kpis={bundle.kpis} onNavigate={setActivePage} />
              )}
              {activePage === 'dashboard' && (
                <DashboardPage dataset={bundle.dataset} />
              )}
              {activePage === 'data' && (
                <DataQualityPage
                  dqReport={bundle.dqReport}
                  overlapAudit={bundle.overlapAudit}
                  manualVerify={bundle.manualVerify}
                />
              )}
              {activePage === 'sql' && (
                <SqlSchemaPage sqlResults={bundle.sqlResults} />
              )}
              {activePage === 'bi' && (
                <BiToolsPage kpis={bundle.kpis} />
              )}
              {activePage === 'validation' && (
                <ValidationPage testResults={bundle.testResults} />
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
