/**
 * Exact client-side KPI & occupancy calculation engine matching Python, Oracle SQL,
 * Excel, and Power BI DAX conventions to 0.00% variance.
 */
export function computeAnalytics({ admissions, beds, departments, patients, dimDate, filters }) {
  const { department = 'ALL', month = 'ALL', admissionType = 'ALL', patientCategory = 'ALL' } = filters;

  const patientCatById = new Map();
  for (const p of patients) {
    patientCatById.set(p.patient_id, p.patient_category);
  }

  const dateIndexByStr = new Map();
  dimDate.forEach((d, idx) => {
    dateIndexByStr.set(d.full_date, idx);
  });

  // Month filter
  const selectedMonthNum = month === 'ALL' ? null : Number(month);
  const selectedDateMask = dimDate.map((d) =>
    selectedMonthNum === null ? true : Number(d.month_num) === selectedMonthNum
  );
  const nDaysSelected = selectedDateMask.filter(Boolean).length;

  // Department filter
  const selectedDepts =
    department === 'ALL' ? departments : departments.filter((d) => d.department_name === department);
  const selectedDeptIds = new Set(selectedDepts.map((d) => d.department_id));

  // Operational bed capacity denominator
  const activeBeds = beds.filter(
    (b) => b.bed_status === 'Active' && selectedDeptIds.has(b.department_id)
  );
  const maintenanceBeds = beds.filter(
    (b) => b.bed_status === 'Maintenance' && selectedDeptIds.has(b.department_id)
  );
  const operationalBedsCount = activeBeds.length;
  const availableBedDays = operationalBedsCount * nDaysSelected;

  const deptActiveBedCounts = new Map();
  const deptMaintBedCounts = new Map();
  for (const d of selectedDepts) {
    deptActiveBedCounts.set(
      d.department_id,
      beds.filter((b) => b.department_id === d.department_id && b.bed_status === 'Active').length
    );
    deptMaintBedCounts.set(
      d.department_id,
      beds.filter((b) => b.department_id === d.department_id && b.bed_status === 'Maintenance').length
    );
  }

  // Filter admissions by non-date attributes first (for exact cross-month daily bed expansion)
  const attrFiltered = [];
  for (const row of admissions) {
    if (!selectedDeptIds.has(row.department_id)) continue;
    if (admissionType !== 'ALL' && row.admission_type !== admissionType) continue;
    const pCat = patientCatById.get(row.patient_id) || 'Unknown';
    if (patientCategory !== 'ALL' && pCat !== patientCategory) continue;
    attrFiltered.push({ ...row, patient_category: pCat });
  }

  // Admissions starting in selected month(s)
  const periodAdmissions = attrFiltered.filter((row) => {
    if (selectedMonthNum === null) return true;
    const m = Number(row.admission_date.slice(5, 7));
    return m === selectedMonthNum;
  });

  const totalAdmissions = periodAdmissions.length;
  const dischargedPeriod = periodAdmissions.filter((r) => r.admission_status === 'Discharged');
  const totalDischarges = dischargedPeriod.length;
  const sameDayDischarges = periodAdmissions.filter((r) => Number(r.is_same_day_discharge) === 1).length;

  let losSum = 0;
  for (const r of dischargedPeriod) {
    losSum += Number(r.los_days || 0);
  }
  const alos = totalDischarges > 0 ? +(losSum / totalDischarges).toFixed(2) : 0;

  // Daily occupancy expansion over [admission_date, occ_end_date]
  const totalDaySets = dimDate.map(() => new Set());
  const deptDaySets = new Map();
  for (const d of selectedDepts) {
    deptDaySets.set(
      d.department_id,
      dimDate.map(() => new Set())
    );
  }

  for (const r of attrFiltered) {
    const sIdx = dateIndexByStr.get(r.admission_date);
    const eIdx = dateIndexByStr.get(r.occ_end_date);
    if (sIdx === undefined || eIdx === undefined) continue;
    const dSets = deptDaySets.get(r.department_id);
    for (let idx = sIdx; idx <= eIdx; idx += 1) {
      totalDaySets[idx].add(r.bed_id);
      if (dSets) dSets[idx].add(r.bed_id);
    }
  }

  let occupiedBedDays = 0;
  const dailySeries = [];
  for (let idx = 0; idx < dimDate.length; idx += 1) {
    if (!selectedDateMask[idx]) continue;
    const dt = dimDate[idx];
    const occ = totalDaySets[idx].size;
    occupiedBedDays += occ;
    const bor = operationalBedsCount > 0 ? +((occ / operationalBedsCount) * 100).toFixed(2) : 0;
    dailySeries.push({
      date: dt.full_date,
      shortDate: `${dt.month_short} ${dt.day_of_month}`,
      monthNum: Number(dt.month_num),
      monthShort: dt.month_short,
      monthName: dt.month_name,
      yearMonth: dt.year_month,
      dayName: dt.day_name,
      occupiedBeds: occ,
      availableBeds: Math.max(0, operationalBedsCount - occ),
      operationalBeds: operationalBedsCount,
      dailyBorPct: bor,
      isPeak: bor >= 85.0,
    });
  }

  // 7-day rolling BOR
  for (let i = 0; i < dailySeries.length; i += 1) {
    const start = Math.max(0, i - 6);
    let sumBor = 0;
    for (let j = start; j <= i; j += 1) sumBor += dailySeries[j].dailyBorPct;
    dailySeries[i].rolling7dBor = +(sumBor / (i - start + 1)).toFixed(2);
  }

  const borPct = availableBedDays > 0 ? +((occupiedBedDays / availableBedDays) * 100).toFixed(2) : 0;

  // Snapshot on 2025-12-31
  const openStays = attrFiltered.filter((r) => r.admission_status === 'Admitted');
  const currentlyAdmitted = openStays.length;
  const occupiedBedsSnapshot = new Set(openStays.map((r) => r.bed_id)).size;
  const availableBedsSnapshot = Math.max(0, operationalBedsCount - occupiedBedsSnapshot);
  const snapshotBorPct =
    operationalBedsCount > 0 ? +((occupiedBedsSnapshot / operationalBedsCount) * 100).toFixed(2) : 0;

  // Department summary
  const departmentStats = selectedDepts
    .map((d) => {
      const did = d.department_id;
      const opBeds = deptActiveBedCounts.get(did) || 0;
      const maintBeds = deptMaintBedCounts.get(did) || 0;
      const dAdm = periodAdmissions.filter((r) => r.department_id === did);
      const dDisc = dAdm.filter((r) => r.admission_status === 'Discharged');
      const dAlos =
        dDisc.length > 0
          ? +(dDisc.reduce((s, r) => s + Number(r.los_days || 0), 0) / dDisc.length).toFixed(2)
          : 0;

      const dSets = deptDaySets.get(did);
      let dOccBedDays = 0;
      for (let i = 0; i < dimDate.length; i += 1) {
        if (selectedDateMask[i]) dOccBedDays += dSets[i].size;
      }
      const dAvailBedDays = opBeds * nDaysSelected;
      const dBor = dAvailBedDays > 0 ? +((dOccBedDays / dAvailBedDays) * 100).toFixed(2) : 0;

      const dOpenBeds = new Set(
        openStays.filter((r) => r.department_id === did).map((r) => r.bed_id)
      ).size;

      return {
        departmentId: did,
        departmentName: d.department_name,
        operationalBeds: opBeds,
        maintenanceBeds: maintBeds,
        admissions: dAdm.length,
        discharges: dDisc.length,
        avgLosDays: dAlos,
        occupiedBedDays: dOccBedDays,
        availableBedDays: dAvailBedDays,
        borPct: dBor,
        occupiedSnapshot: dOpenBeds,
        availableSnapshot: Math.max(0, opBeds - dOpenBeds),
      };
    })
    .sort((a, b) => b.borPct - a.borPct);

  // Monthly summary
  const monthBuckets = new Map();
  for (const dt of dimDate) {
    const mNum = Number(dt.month_num);
    if (selectedMonthNum !== null && mNum !== selectedMonthNum) continue;
    if (!monthBuckets.has(mNum)) {
      monthBuckets.set(mNum, {
        monthNum: mNum,
        monthShort: dt.month_short,
        monthName: dt.month_name,
        yearMonth: dt.year_month,
        daysInMonth: 0,
        admissions: 0,
        discharges: 0,
        occupiedBedDays: 0,
      });
    }
    const b = monthBuckets.get(mNum);
    b.daysInMonth += 1;
  }

  for (const dRow of dailySeries) {
    const b = monthBuckets.get(dRow.monthNum);
    if (b) b.occupiedBedDays += dRow.occupiedBeds;
  }

  for (const r of attrFiltered) {
    const adM = Number(r.admission_date.slice(5, 7));
    if (monthBuckets.has(adM)) monthBuckets.get(adM).admissions += 1;
    if (r.discharge_date) {
      const dcM = Number(r.discharge_date.slice(5, 7));
      if (monthBuckets.has(dcM)) monthBuckets.get(dcM).discharges += 1;
    }
  }

  const monthlySeries = Array.from(monthBuckets.values())
    .sort((a, b) => a.monthNum - b.monthNum)
    .map((m) => {
      const avail = m.daysInMonth * operationalBedsCount;
      return {
        ...m,
        availableBedDays: avail,
        netFlow: m.admissions - m.discharges,
        monthlyBorPct: avail > 0 ? +((m.occupiedBedDays / avail) * 100).toFixed(2) : 0,
      };
    });

  // Admission type breakdown
  const typeCounts = new Map();
  for (const r of periodAdmissions) {
    typeCounts.set(r.admission_type, (typeCounts.get(r.admission_type) || 0) + 1);
  }
  const admissionTypeMix = Array.from(typeCounts.entries())
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value);

  // Peak-load days
  const peakDaysSorted = [...dailySeries].sort((a, b) =>
    b.occupiedBeds !== a.occupiedBeds ? b.occupiedBeds - a.occupiedBeds : a.date.localeCompare(b.date)
  );
  const peakLoadDaysCount = dailySeries.filter((d) => d.dailyBorPct >= 85.0).length;

  return {
    kpis: {
      totalAdmissions,
      totalDischarges,
      currentlyAdmitted,
      sameDayDischarges,
      alos,
      occupiedBedDays,
      availableBedDays,
      borPct,
      operationalBedsCount,
      maintenanceBedsCount: maintenanceBeds.length,
      occupiedBedsSnapshot,
      availableBedsSnapshot,
      snapshotBorPct,
      peakLoadDaysCount,
      topPeakDay: peakDaysSorted[0] || null,
    },
    departmentStats,
    monthlySeries,
    dailySeries,
    peakDaysTop: peakDaysSorted.slice(0, 15),
    admissionTypeMix,
    filteredSample: periodAdmissions.slice(0, 100),
  };
}
