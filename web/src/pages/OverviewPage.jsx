import React from 'react';
import {
  ArrowRight,
  DollarSign,
  PackageCheck,
  TrendingUp,
  Users,
  ShoppingCart,
} from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { formatUsd } from '../utils/analyticsEngine';

const BUSINESS_QUESTIONS = [
  {
    q: 'What is the overall net revenue, net profit, and operating margin across CY 2023-2024?',
    a: 'Across 6,985 valid orders (21,026 units sold), Net Sales total $76,593,140.89 after $18,881,063.40 in discounts (20.0% avg discount), yielding $25,077,200.42 in Profit at a healthy 32.74% operating margin.',
  },
  {
    q: 'Which product categories and top SKUs drive the majority of enterprise retail revenue?',
    a: 'Electronics ($37.54M, 49.0% share) and Furniture ($26.05M, 34.0% share) combine for 83.0% of total Net Sales. LED Monitor ($7.86M across 402 orders) leads all 25 SKUs, followed by Wireless Mouse ($7.70M) and USB-C Hub ($7.52M).',
  },
  {
    q: 'How do geographic regions perform on revenue share, average order value (AOV), and return rate?',
    a: 'East leads Net Sales at $19.93M (26.0% share, highest AOV $11,325.10, lowest return rate 11.88%), closely followed by West ($19.73M, 25.8%) and South ($18.88M, 24.6%), while North trails slightly at $18.05M with the highest return rate (13.28%).',
  },
  {
    q: 'Which months experience peak vs slow seasonal demand across the 24-month window?',
    a: 'Monthly Net Sales peaked in October 2024 at $3,857,735.51 (314 orders, +21.14% MoM) and hit a seasonal trough in June 2024 at $2,322,091.44 (248 orders), showing strong Q4 retail replenishment momentum.',
  },
  {
    q: 'How do delivery SLAs and return rates behave across fulfillment modes?',
    a: 'Delivered orders average 5.65 days across 6,880 completed shipments (105 pending/in-transit). Same-Day shipping averages 5.77 days with a 12.68% return rate—exposing an urgent logistics SLA gap vs Standard (5.65d) and Express (5.63d).',
  },
];

export default function OverviewPage({ kpis, onNavigate }) {
  const k = kpis.kpis;
  const rec = kpis.data_reconciliation;

  return (
    <div>
      <div className="notice-banner">
        <PackageCheck size={18} />
        <div>
          <strong>Project No. 14 (Hospital Admissions &amp; Bed Occupancy Dashboard) — Active Dataset: retail_customer_sales_dataset.csv:</strong> Reconciled {rec.raw_rows.toLocaleString()} raw multi-format CSV records into {rec.clean_rows.toLocaleString()} valid Star Schema records ({rec.quarantined_rows} quarantined; {rec.pending_deliveries} pending deliveries retained). Candidate: <strong>Royal Vshishtha (Roll No: 2500321530161)</strong> | HCLTech Career Shaper.
        </div>
      </div>

      <div className="grid-kpi">
        <KpiCard
          title="Total Net Sales"
          value={formatUsd(k.total_net_sales, true)}
          subtitle={`Gross: ${formatUsd(k.total_gross_sales, true)}`}
          icon={DollarSign}
          accent="teal"
        />
        <KpiCard
          title="Total Net Profit"
          value={formatUsd(k.total_profit, true)}
          subtitle={`Margin: ${k.profit_margin_pct}%`}
          icon={TrendingUp}
          accent="blue"
        />
        <KpiCard
          title="Clean Transactions"
          value={Number(k.total_transactions).toLocaleString()}
          subtitle={`${Number(k.total_units_sold).toLocaleString()} total units sold`}
          icon={ShoppingCart}
          accent="navy"
        />
        <KpiCard
          title="Active Customers"
          value={Number(k.distinct_customers).toLocaleString()}
          subtitle={`Avg Order Value: ${formatUsd(k.avg_order_value)}`}
          icon={Users}
          accent="amber"
        />
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Executive Problem Statement</h2>
              <p className="card-subtitle">Retail omni-channel revenue, discounting & logistics analytics</p>
            </div>
            <button type="button" className="btn btn-primary" onClick={() => onNavigate('dashboard')}>
              Open Live Dashboard <ArrowRight size={15} />
            </button>
          </div>
          <p style={{ marginTop: 0, color: 'var(--text-secondary)', fontSize: '0.91rem' }}>
            Retail managers lacked unified visibility into net profitability because multi-format date strings, 84 duplicate transaction entries, missing discount percentages, and 15 negative delivery durations distorted headline totals across regional stores.
          </p>
          <p style={{ marginBottom: 0, color: 'var(--text-secondary)', fontSize: '0.91rem' }}>
            This end-to-end platform cleanses every record deterministically in Python, enforces relational integrity in an Oracle SQL Star Schema, validates 100% numeric parity via Pytest, and delivers interactive slice-and-dice KPI exploration in React, Streamlit, Power BI, and Excel.
          </p>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Project Architecture & Stakeholders</h2>
              <p className="card-subtitle">Academic deliverable by Royal Vshishtha | Roll No: 2500321530161</p>
            </div>
          </div>
          <ul style={{ margin: 0, paddingLeft: '1.15rem', color: 'var(--text-secondary)', fontSize: '0.89rem', lineHeight: 1.7 }}>
            <li><strong>Executive Leadership:</strong> Monitor $76.59M net revenue, $25.08M profit, and discount erosion ($18.88M).</li>
            <li><strong>Category Merchandisers:</strong> Optimize Electronics ($37.54M) & Furniture ($26.05M) SKU inventory.</li>
            <li><strong>Regional Operations Managers:</strong> Benchmark East/West/South/North store profitability & return rates.</li>
            <li><strong>Fulfillment Logistics Leads:</strong> Resolve the 5.77-day Same-Day SLA anomaly and clear {rec.pending_deliveries} pending deliveries.</li>
            <li><strong>BI & Data Engineering Stack:</strong> Python Pandas, Matplotlib, Oracle SQL Star Schema, Pytest, Power BI & React/Streamlit.</li>
          </ul>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Five Core Business Questions Answered</h2>
            <p className="card-subtitle">Reconciled directly across Python Pandas and Oracle SQL analytical views</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: '34%' }}>Business Question</th>
                <th>Verified Analytical Finding (CY 2023-2024)</th>
              </tr>
            </thead>
            <tbody>
              {BUSINESS_QUESTIONS.map((item) => (
                <tr key={item.q}>
                  <td><strong>{item.q}</strong></td>
                  <td style={{ color: 'var(--text-secondary)' }}>{item.a}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
