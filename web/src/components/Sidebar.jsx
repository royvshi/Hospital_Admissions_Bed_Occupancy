import React from 'react';
import {
  ShoppingBag,
  BarChart3,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  Home,
  ShieldCheck,
} from 'lucide-react';
import { formatUsd } from '../utils/analyticsEngine';

const NAV_ITEMS = [
  { id: 'overview', label: 'Project Overview', icon: Home },
  { id: 'dashboard', label: 'Live Sales Dashboard', icon: BarChart3 },
  { id: 'data', label: 'Data & Quality Audit', icon: ShieldCheck },
  { id: 'sql', label: 'SQL & Star Schema', icon: Database },
  { id: 'bi', label: 'Power BI, Excel & Python', icon: FileSpreadsheet },
  { id: 'validation', label: 'Automated Test Suite', icon: CheckCircle2 },
];

export default function Sidebar({ activePage, onNavigate, summaryKpis }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-icon">
          <ShoppingBag size={20} />
        </div>
        <div>
          <div className="brand-title">Hospital Analytics</div>
          <div className="brand-sub">Project #14 | Royal Vshishtha</div>
        </div>
      </div>

      <div className="nav-section-label">Navigation</div>
      <nav>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-btn ${activePage === item.id ? 'active' : ''}`}
              onClick={() => onNavigate(item.id)}
            >
              <Icon size={17} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <strong>Verified Project #14 Baseline</strong>
        {summaryKpis ? (
          <div>
            <div>Orders: {Number(summaryKpis.total_transactions).toLocaleString()} Clean</div>
            <div>Net Sales: {formatUsd(summaryKpis.total_net_sales, true)}</div>
            <div>Profit: {formatUsd(summaryKpis.total_profit, true)} ({summaryKpis.profit_margin_pct}%)</div>
            <div>Avg Order: {formatUsd(summaryKpis.avg_order_value)}</div>
          </div>
        ) : (
          <div>Loading retail metrics...</div>
        )}
      </div>
    </aside>
  );
}
