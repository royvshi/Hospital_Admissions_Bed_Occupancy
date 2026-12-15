import React, { useEffect, useState } from 'react';
import Sidebar from './components/Sidebar';
import OverviewPage from './pages/OverviewPage';
import DashboardPage from './pages/DashboardPage';
import DataQualityPage from './pages/DataQualityPage';
import SqlSchemaPage from './pages/SqlSchemaPage';
import BiToolsPage from './pages/BiToolsPage';
import ValidationPage from './pages/ValidationPage';
import { fetchCsv, fetchJson } from './utils/csvParser';

const PAGE_TITLES = {
  overview: [
    'Hospital Admissions & Bed Occupancy Dashboard',
    'Project No. 14 | Royal Vshishtha (2500321530161) | Active Dataset: retail_customer_sales_dataset.csv',
  ],
  dashboard: [
    'Hospital Admissions & Bed Occupancy Dashboard — Live Analytics',
    'Project No. 14 | Interactive Region, Product Category, Segment, Year & Delivery Mode Slicers (USD)',
  ],
  data: [
    'Data Hygiene, Cleaning & Reconciliation Audit',
    'Project No. 14 | 7,084 Raw Records -> 6,985 Valid Star Schema Rows + 99 Quarantined Outliers',
  ],
  sql: [
    'Oracle SQL Star Schema & Analytical Queries',
    'Project No. 14 | ER & Dimensional Star Architecture + 7 Reconciled SQL Query Views',
  ],
  bi: [
    'Power BI DAX, Excel Reconciliation & Python Charts',
    'Project No. 14 | Publication-Grade Matplotlib Visuals, DAX Measures & Spreadsheet Cross-Checks',
  ],
  validation: [
    'Automated Pipeline Testing & Quality Assurance',
    'Project No. 14 | 10-Point Python Pytest Audit Confirming Financial & Relational Parity',
  ],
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
          customers,
          products,
          locations,
          dimDate,
          factSales,
          dqReport,
          quarantined,
          testResults,
          q1, q2, q3, q4, q5, q6, q7,
        ] = await Promise.all([
          fetchJson('/data/kpis.json'),
          fetchCsv('/data/dim_customers.csv'),
          fetchCsv('/data/dim_products.csv'),
          fetchCsv('/data/dim_locations.csv'),
          fetchCsv('/data/dim_date.csv'),
          fetchCsv('/data/fact_retail_sales.csv'),
          fetchCsv('/data/data_quality_report.csv'),
          fetchCsv('/data/quarantined_retail_records.csv'),
          fetchCsv('/data/test_results.csv'),
          fetchCsv('/data/sql_results/q1_kpi_summary.csv'),
          fetchCsv('/data/sql_results/q2_top_products.csv'),
          fetchCsv('/data/sql_results/q3_monthly_sales_mom.csv'),
          fetchCsv('/data/sql_results/q4_regional_performance.csv'),
          fetchCsv('/data/sql_results/q5_category_performance.csv'),
          fetchCsv('/data/sql_results/q6_segment_age_cohort.csv'),
          fetchCsv('/data/sql_results/q7_delivery_and_returns.csv'),
        ]);

        if (!cancelled) {
          setBundle({
            kpis: kpisRes,
            dataset: { customers, products, locations, dimDate, factSales },
            dqReport,
            quarantined,
            testResults,
            sqlResults: {
              'q1_kpi_summary.csv': q1,
              'q2_top_products.csv': q2,
              'q3_monthly_sales_mom.csv': q3,
              'q4_regional_performance.csv': q4,
              'q5_category_performance.csv': q5,
              'q6_segment_age_cohort.csv': q6,
              'q7_delivery_and_returns.csv': q7,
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

  const [title, subtitle] = PAGE_TITLES[activePage] || PAGE_TITLES.dashboard;

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        summaryKpis={bundle?.kpis?.kpis}
      />

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">
            <h1>{title}</h1>
            <p>{subtitle}</p>
          </div>
          <div className="status-pills">
            <span className="pill pill-blue">Jan 2023 - Dec 2024 (24 Mos)</span>
            <span className="pill pill-teal">Currency: USD ($)</span>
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
              <p style={{ margin: 0 }}>Loading verified Retail Customer Sales dataset...</p>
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
                <DashboardPage factSales={bundle.dataset.factSales} />
              )}
              {activePage === 'data' && (
                <DataQualityPage
                  dqReport={bundle.dqReport}
                  quarantined={bundle.quarantined}
                  reconciliation={bundle.kpis.data_reconciliation}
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
