import React, { useMemo, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Activity, BedDouble, Calendar, Clock, RotateCcw, Users } from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { computeAnalytics } from '../utils/analyticsEngine';

const PIE_COLORS = ['#1B365D', '#0D5C63', '#2563EB', '#D97706', '#64748B'];

export default function DashboardPage({ dataset }) {
  const [department, setDepartment] = useState('ALL');
  const [month, setMonth] = useState('ALL');
  const [admissionType, setAdmissionType] = useState('ALL');
  const [patientCategory, setPatientCategory] = useState('ALL');

  const monthsList = useMemo(() => {
    const seen = new Map();
    for (const d of dataset.dimDate) {
      const m = Number(d.month_num);
      if (!seen.has(m)) seen.set(m, d.month_name);
    }
    return Array.from(seen.entries()).sort((a, b) => a[0] - b[0]);
  }, [dataset.dimDate]);

  const analytics = useMemo(
    () =>
      computeAnalytics({
        admissions: dataset.admissions,
        beds: dataset.beds,
        departments: dataset.departments,
        patients: dataset.patients,
        dimDate: dataset.dimDate,
        filters: { department, month, admissionType, patientCategory },
      }),
    [dataset, department, month, admissionType, patientCategory]
  );

  const { kpis, departmentStats, monthlySeries, dailySeries, peakDaysTop, admissionTypeMix, filteredSample } = analytics;

  const resetFilters = () => {
    setDepartment('ALL');
    setMonth('ALL');
    setAdmissionType('ALL');
    setPatientCategory('ALL');
  };

  return (
    <div>
      {/* Interactive Slicer Filter Bar */}
      <div className="filter-bar">
        <div className="filter-group">
          <label htmlFor="flt-dept">Department</label>
          <select id="flt-dept" value={department} onChange={(e) => setDepartment(e.target.value)}>
            <option value="ALL">All Departments (6)</option>
            {dataset.departments.map((d) => (
              <option key={d.department_id} value={d.department_name}>
                {d.department_name}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="flt-month">Month (2025)</label>
          <select id="flt-month" value={month} onChange={(e) => setMonth(e.target.value)}>
            <option value="ALL">All Months (Jan–Dec)</option>
            {monthsList.map(([mNum, mName]) => (
              <option key={mNum} value={String(mNum)}>
                {mName} 2025
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="flt-type">Admission Type</label>
          <select id="flt-type" value={admissionType} onChange={(e) => setAdmissionType(e.target.value)}>
            <option value="ALL">All Admission Types</option>
            {['Emergency', 'Elective', 'Urgent', 'Referral', 'Unknown'].map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label htmlFor="flt-cat">Patient Category</label>
          <select id="flt-cat" value={patientCategory} onChange={(e) => setPatientCategory(e.target.value)}>
            <option value="ALL">All Categories</option>
            {['Pediatric', 'Adult', 'Senior'].map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div>
          <button type="button" className="btn" style={{ width: '100%' }} onClick={resetFilters}>
            <RotateCcw size={15} />
            Reset Filters
          </button>
        </div>
      </div>

      {/* KPI Summary Cards */}
      <div className="grid-kpi">
        <KpiCard
          title="Total Admissions"
          value={kpis.totalAdmissions.toLocaleString()}
          subtitle={`${kpis.totalDischarges.toLocaleString()} Discharged | ${kpis.sameDayDischarges} Same-Day`}
          icon={Users}
          accent="navy"
        />
        <KpiCard
          title="Avg Length of Stay"
          value={`${kpis.alos} days`}
          subtitle="Completed stays (same-day = 1 day)"
          icon={Clock}
          accent="teal"
        />
        <KpiCard
          title="Bed Occupancy Rate"
          value={`${kpis.borPct}%`}
          subtitle={`${kpis.occupiedBedDays.toLocaleString()} / ${kpis.availableBedDays.toLocaleString()} bed-days`}
          icon={Activity}
          accent="blue"
        />
        <KpiCard
          title="Available Beds (Dec 31)"
          value={`${kpis.availableBedsSnapshot} / ${kpis.operationalBedsCount}`}
          subtitle={`${kpis.occupiedBedsSnapshot} Occupied (${kpis.snapshotBorPct}%) | ${kpis.maintenanceBedsCount} Maint.`}
          icon={BedDouble}
          accent="amber"
        />
        <KpiCard
          title="Peak-Load Days (≥85%)"
          value={`${kpis.peakLoadDaysCount} days`}
          subtitle={
            kpis.topPeakDay
              ? `Peak: ${kpis.topPeakDay.dailyBorPct}% (${kpis.topPeakDay.date})`
              : 'No data'
          }
          icon={Calendar}
          accent="crimson"
        />
      </div>

      {/* Row 1 Charts: Monthly Trend + Department BOR */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Monthly Admissions vs Discharges Trend</h2>
              <p className="card-subtitle">Comparing patient inflows and completed discharges across CY 2025</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 310 }}>
            <ResponsiveContainer>
              <LineChart data={monthlySeries} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="monthShort" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="admissions" name="Admissions" stroke="#1B365D" strokeWidth={2.5} dot={{ r: 4 }} />
                <Line type="monotone" dataKey="discharges" name="Discharges" stroke="#0D9488" strokeWidth={2.3} strokeDasharray="5 4" dot={{ r: 3.5 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Department-Wise Bed Occupancy Rate (%)</h2>
              <p className="card-subtitle">Calculated against each department's Active operational beds (85% critical line)</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 310 }}>
            <ResponsiveContainer>
              <BarChart data={departmentStats} layout="vertical" margin={{ top: 10, right: 25, left: 30, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
                <YAxis type="category" dataKey="departmentName" width={135} tick={{ fontSize: 11.5 }} />
                <Tooltip formatter={(val) => [`${val}%`, 'BOR']} />
                <ReferenceLine x={85} stroke="#DC2626" strokeDasharray="4 4" label={{ value: '85%', fill: '#DC2626', fontSize: 11 }} />
                <Bar dataKey="borPct" name="Bed Occupancy %" radius={[0, 6, 6, 0]}>
                  {departmentStats.map((entry) => (
                    <Cell
                      key={entry.departmentId}
                      fill={entry.borPct >= 85 ? '#DC2626' : entry.borPct >= 75 ? '#D97706' : '#2563EB'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Row 2 Charts: Daily Bed Occupancy Peak-Load + Department ALOS + Admission Mix */}
      <div className="card" style={{ marginBottom: '1.15rem' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Daily Bed Occupancy Rate & Peak-Load Monitoring</h2>
            <p className="card-subtitle">Daily census across selected calendar days with 7-day rolling average and 85% alert threshold</p>
          </div>
        </div>
        <div style={{ width: '100%', height: 310 }}>
          <ResponsiveContainer>
            <AreaChart data={dailySeries} margin={{ top: 10, right: 20, left: 0, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="shortDate" minTickGap={22} tick={{ fontSize: 11 }} />
              <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
              <Tooltip
                formatter={(val, name) => [name.includes('BOR') ? `${val}%` : val, name]}
                labelFormatter={(lbl, payload) => (payload?.[0]?.payload ? `${payload[0].payload.date} (${payload[0].payload.dayName})` : lbl)}
              />
              <Legend />
              <ReferenceLine y={85} stroke="#DC2626" strokeDasharray="4 4" />
              <Area type="monotone" dataKey="dailyBorPct" name="Daily BOR (%)" stroke="#2563EB" fill="#93C5FD" fillOpacity={0.28} strokeWidth={1.6} />
              <Line type="monotone" dataKey="rolling7dBor" name="7-Day Rolling BOR (%)" stroke="#1B365D" strokeWidth={2.3} dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Average Length of Stay (ALOS) by Department</h2>
              <p className="card-subtitle">Mean completed stay duration in days</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={departmentStats} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="departmentName" tick={{ fontSize: 11 }} interval={0} angle={-12} textAnchor="end" height={50} />
                <YAxis tick={{ fontSize: 12 }} unit="d" />
                <Tooltip formatter={(val) => [`${val} days`, 'ALOS']} />
                <ReferenceLine y={kpis.alos} stroke="#DC2626" strokeDasharray="4 4" />
                <Bar dataKey="avgLosDays" name="ALOS (Days)" fill="#0D5C63" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Admission Type Distribution</h2>
              <p className="card-subtitle">Share of Emergency, Elective, Urgent, and Referral encounters</p>
            </div>
          </div>
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={admissionTypeMix}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={58}
                  outerRadius={96}
                  paddingAngle={2}
                  label={({ name, percent }) => `${name} (${(percent * 100).toFixed(1)}%)`}
                >
                  {admissionTypeMix.map((entry, idx) => (
                    <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Tables: Top Peak Days & Filtered Sample */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Top 15 Peak-Load Days</h2>
              <p className="card-subtitle">Ranked by highest simultaneous physical beds occupied</p>
            </div>
          </div>
          <div className="table-wrap" style={{ maxHeight: 330 }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Day</th>
                  <th className="num">Occupied</th>
                  <th className="num">Available</th>
                  <th className="num">Daily BOR</th>
                </tr>
              </thead>
              <tbody>
                {peakDaysTop.map((d) => (
                  <tr key={d.date}>
                    <td className="mono">{d.date}</td>
                    <td>{d.dayName}</td>
                    <td className="num">{d.occupiedBeds} / {d.operationalBeds}</td>
                    <td className="num">{d.availableBeds}</td>
                    <td className="num">
                      <span className={`pill ${d.dailyBorPct >= 85 ? 'pill-red' : 'pill-amber'}`}>
                        {d.dailyBorPct}%
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Department Utilization Snapshot Table</h2>
              <p className="card-subtitle">Annual BOR, ALOS, and 2025-12-31 bed availability</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Department</th>
                  <th className="num">Active Beds</th>
                  <th className="num">Admissions</th>
                  <th className="num">ALOS</th>
                  <th className="num">Annual BOR</th>
                  <th className="num">Avail (Dec 31)</th>
                </tr>
              </thead>
              <tbody>
                {departmentStats.map((d) => (
                  <tr key={d.departmentId}>
                    <td><strong>{d.departmentName}</strong></td>
                    <td className="num">{d.operationalBeds}</td>
                    <td className="num">{d.admissions.toLocaleString()}</td>
                    <td className="num">{d.avgLosDays} d</td>
                    <td className="num"><strong>{d.borPct}%</strong></td>
                    <td className="num">{d.availableSnapshot} / {d.operationalBeds}</td>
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
            <h2 className="card-title">Filtered Admissions Explorer (Showing First {filteredSample.length} Records)</h2>
            <p className="card-subtitle">Live preview of cleaned records matching active slicer filters</p>
          </div>
        </div>
        <div className="table-wrap" style={{ maxHeight: 320 }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Admission ID</th>
                <th>Patient</th>
                <th>Category</th>
                <th>Department</th>
                <th>Bed ID</th>
                <th>Admit Date</th>
                <th>Discharge Date</th>
                <th>Status</th>
                <th className="num">LOS</th>
                <th className="num">Bed-Days</th>
              </tr>
            </thead>
            <tbody>
              {filteredSample.map((r) => (
                <tr key={r.admission_id}>
                  <td className="mono">{r.admission_id}</td>
                  <td className="mono">{r.patient_id}</td>
                  <td>{r.patient_category}</td>
                  <td>{r.department_name}</td>
                  <td className="mono">{r.bed_id}</td>
                  <td className="mono">{r.admission_date}</td>
                  <td className="mono">{r.discharge_date || '— (Open)'}</td>
                  <td>
                    <span className={`pill ${r.admission_status === 'Admitted' ? 'pill-amber' : 'pill-teal'}`}>
                      {r.admission_status}
                    </span>
                  </td>
                  <td className="num">{r.los_days || 'NULL'}</td>
                  <td className="num">{r.bed_days}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
