import React, { useMemo, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  DollarSign,
  Package,
  RotateCcw,
  ShoppingCart,
  TrendingUp,
  Truck,
} from 'lucide-react';
import KpiCard from '../components/KpiCard';
import {
  computeFilteredRetailAnalytics,
  extractFilterOptions,
  formatUsd,
} from '../utils/analyticsEngine';

const CATEGORY_COLORS = ['#0d9488', '#2563eb', '#4f46e5', '#d97706', '#0f766e'];

export default function DashboardPage({ factSales }) {
  const options = useMemo(() => extractFilterOptions(factSales), [factSales]);

  const [filters, setFilters] = useState({
    region: 'ALL',
    category: 'ALL',
    segment: 'ALL',
    year: 'ALL',
    deliveryMode: 'ALL',
  });

  const analytics = useMemo(
    () => computeFilteredRetailAnalytics(factSales, filters),
    [factSales, filters]
  );

  const s = analytics.summary;

  const updateFilter = (key, value) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  };

  const resetFilters = () => {
    setFilters({
      region: 'ALL',
      category: 'ALL',
      segment: 'ALL',
      year: 'ALL',
      deliveryMode: 'ALL',
    });
  };

  return (
    <div>
      <div className="filter-bar">
        <div className="filter-group">
          <label htmlFor="flt-region">Region</label>
          <select id="flt-region" value={filters.region} onChange={(e) => updateFilter('region', e.target.value)}>
            <option value="ALL">All Regions (4)</option>
            {options.regions.map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="flt-category">Product Category</label>
          <select id="flt-category" value={filters.category} onChange={(e) => updateFilter('category', e.target.value)}>
            <option value="ALL">All Categories (5)</option>
            {options.categories.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="flt-segment">Customer Segment</label>
          <select id="flt-segment" value={filters.segment} onChange={(e) => updateFilter('segment', e.target.value)}>
            <option value="ALL">All Segments (3)</option>
            {options.segments.map((seg) => (
              <option key={seg} value={seg}>{seg}</option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="flt-year">Order Year</label>
          <select id="flt-year" value={filters.year} onChange={(e) => updateFilter('year', e.target.value)}>
            <option value="ALL">All Years (2023-2024)</option>
            {options.years.map((yr) => (
              <option key={yr} value={yr}>CY {yr}</option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="flt-delivery">Delivery Mode</label>
          <select id="flt-delivery" value={filters.deliveryMode} onChange={(e) => updateFilter('deliveryMode', e.target.value)}>
            <option value="ALL">All Modes (3)</option>
            {options.deliveryModes.map((dm) => (
              <option key={dm} value={dm}>{dm}</option>
            ))}
          </select>
        </div>

        <button type="button" className="btn" onClick={resetFilters}>
          <RotateCcw size={15} /> Reset
        </button>
      </div>

      <div className="grid-kpi">
        <KpiCard
          title="Net Sales (USD)"
          value={formatUsd(s.totalNetSales, true)}
          subtitle={`Gross: ${formatUsd(s.totalGrossSales, true)}`}
          icon={DollarSign}
          accent="teal"
        />
        <KpiCard
          title="Total Net Profit"
          value={formatUsd(s.totalProfit, true)}
          subtitle={`Operating Margin: ${s.profitMarginPct}%`}
          icon={TrendingUp}
          accent="blue"
        />
        <KpiCard
          title="Orders & Units"
          value={s.totalTxns.toLocaleString()}
          subtitle={`${s.totalUnits.toLocaleString()} units | AOV ${formatUsd(s.aov)}`}
          icon={ShoppingCart}
          accent="navy"
        />
        <KpiCard
          title="Delivery SLA & Returns"
          value={`${s.avgDeliveryDays} Days`}
          subtitle={`Return Rate: ${s.returnRatePct}% | Pending: ${s.pendingDeliveries}`}
          icon={Truck}
          accent={s.returnRatePct > 13 ? 'amber' : 'teal'}
        />
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Monthly Net Sales & Profit Trend ($M USD)</h2>
              <p className="card-subtitle">Revenue velocity & profitability across the selected period</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 290 }}>
            <ResponsiveContainer>
              <ComposedChart data={analytics.monthlySeries} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="yearMonth" tick={{ fontSize: 11 }} />
                <YAxis tickFormatter={(v) => `$${v}M`} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(val) => `$${Number(val).toFixed(2)}M`} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="netSalesM" name="Net Sales ($M)" fill="#0d9488" radius={[4, 4, 0, 0]} />
                <Line type="monotone" dataKey="profitM" name="Profit ($M)" stroke="#1b365d" strokeWidth={2.5} dot={{ r: 3 }} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Product Category Net Sales vs Profit ($M USD)</h2>
              <p className="card-subtitle">Electronics &amp; Furniture account for &gt;80% of retail revenue</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 290 }}>
            <ResponsiveContainer>
              <BarChart data={analytics.categoryRows} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis tickFormatter={(v) => `$${v}M`} tick={{ fontSize: 11 }} />
                <Tooltip formatter={(val) => `$${Number(val).toFixed(2)}M`} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="netSalesM" name="Net Sales ($M)" radius={[5, 5, 0, 0]}>
                  {analytics.categoryRows.map((entry, idx) => (
                    <Cell key={entry.category} fill={CATEGORY_COLORS[idx % CATEGORY_COLORS.length]} />
                  ))}
                </Bar>
                <Bar dataKey="profitM" name="Net Profit ($M)" fill="#94a3b8" radius={[5, 5, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Regional Performance & Return Rate</h2>
              <p className="card-subtitle">East, West, South & North revenue distribution (USD)</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={analytics.regionalRows} layout="vertical" margin={{ top: 6, right: 20, left: 10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tickFormatter={(v) => `$${v}M`} tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="region" width={60} tick={{ fontSize: 12, fontWeight: 600 }} />
                <Tooltip formatter={(val) => `$${Number(val).toFixed(2)}M`} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="netSalesM" name="Net Sales ($M)" fill="#0d9488" radius={[0, 4, 4, 0]} />
                <Bar dataKey="profitM" name="Net Profit ($M)" fill="#2563eb" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Top Revenue-Generating Products (Filtered Slice)</h2>
              <p className="card-subtitle">Ranked by cumulative Net Sales USD with margin %</p>
            </div>
            <Package size={18} color="#0d9488" />
          </div>
          <div className="table-wrap" style={{ maxHeight: 260 }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Category</th>
                  <th className="num">Orders</th>
                  <th className="num">Net Sales</th>
                  <th className="num">Margin</th>
                </tr>
              </thead>
              <tbody>
                {analytics.topProducts.map((p) => (
                  <tr key={`${p.product}-${p.category}`}>
                    <td><strong>{p.product}</strong></td>
                    <td>{p.category}</td>
                    <td className="num">{p.orders.toLocaleString()}</td>
                    <td className="num">{formatUsd(p.netSales, true)}</td>
                    <td className="num">{p.marginPct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Sample Reconciled Fact Transactions (Top 12 Matching Filters)</h2>
            <p className="card-subtitle">Verified dates (ISO YYYY-MM-DD), normalized labels & financial calculations</p>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Txn ID</th>
                <th>Order Date</th>
                <th>Region</th>
                <th>Segment</th>
                <th>Product</th>
                <th className="num">Qty</th>
                <th className="num">Discount</th>
                <th className="num">Net Sales</th>
                <th className="num">Profit</th>
                <th>Delivery Status</th>
              </tr>
            </thead>
            <tbody>
              {analytics.recentOrders.map((r) => (
                <tr key={r.Transaction_ID}>
                  <td className="mono">{r.Transaction_ID}</td>
                  <td>{r.Order_Date}</td>
                  <td>{r.Region}</td>
                  <td>{r.Customer_Segment}</td>
                  <td>{r.Product}</td>
                  <td className="num">{r.Quantity}</td>
                  <td className="num">{(Number(r.Discount) * 100).toFixed(0)}%</td>
                  <td className="num">{formatUsd(r.Sales)}</td>
                  <td className="num">{formatUsd(r.Profit)}</td>
                  <td>
                    <span className={`pill ${r.Delivery_Status === 'Delivered' ? 'pill-green' : 'pill-amber'}`}>
                      {r.Delivery_Status}
                    </span>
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
