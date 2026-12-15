import React from 'react';

export default function KpiCard({ title, value, subtitle, icon: Icon, accent = 'navy' }) {
  return (
    <div className={`kpi-card ${accent}`}>
      <div className="kpi-top">
        <span>{title}</span>
        {Icon && <Icon size={16} />}
      </div>
      <div className="kpi-value">{value}</div>
      {subtitle && <div className="kpi-sub">{subtitle}</div>}
    </div>
  );
}
