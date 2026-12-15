import React from 'react';
import {
  Activity,
  BarChart3,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  Home,
  ShieldCheck,
} from 'lucide-react';

const NAV_ITEMS = [
  { id: 'overview', label: 'Project Overview', icon: Home, group: 'Project' },
  { id: 'dashboard', label: 'Live KPI Dashboard', icon: BarChart3, group: 'Analytics' },
  { id: 'data', label: 'Data & Quality Audit', icon: ShieldCheck, group: 'Pipeline' },
  { id: 'sql', label: 'SQL & Star Schema', icon: Database, group: 'Pipeline' },
  { id: 'bi', label: 'Power BI, Excel & Python', icon: FileSpreadsheet, group: 'Tools' },
  { id: 'validation', label: 'Testing & P20 Review', icon: CheckCircle2, group: 'Submission' },
];

export default function Sidebar({ activePage, onNavigate, summaryKpis }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-icon">
          <Activity size={20} />
        </div>
        <div>
          <div className="brand-title">Hospital Analytics</div>
          <div className="brand-sub">Project #14 | CY 2025</div>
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
        <strong>Verified CY 2025 Baseline</strong>
        {summaryKpis ? (
          <div>
            <div>Admissions: {summaryKpis.total_admissions.toLocaleString()}</div>
            <div>ALOS: {summaryKpis.average_length_of_stay_days} days</div>
            <div>Overall BOR: {summaryKpis.bed_occupancy_rate_pct}%</div>
            <div>Active Beds: {summaryKpis.operational_beds} / {summaryKpis.total_physical_beds}</div>
          </div>
        ) : (
          <div>Loading dataset metrics...</div>
        )}
      </div>
    </aside>
  );
}
