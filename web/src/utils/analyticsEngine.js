/**
 * Client-side Retail Analytics Engine mirroring Python (03_analysis.py) & Oracle SQL.
 * Computes interactive metrics across dynamic slices in USD ($).
 */

export function formatUsd(val, compact = false) {
  const num = Number(val || 0);
  if (compact) {
    if (Math.abs(num) >= 1e6) return `$${(num / 1e6).toFixed(2)}M`;
    if (Math.abs(num) >= 1e3) return `$${(num / 1e3).toFixed(1)}K`;
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

export function extractFilterOptions(factRows) {
  const regions = new Set();
  const categories = new Set();
  const segments = new Set();
  const years = new Set();
  const months = new Set();
  const deliveryModes = new Set();

  for (const r of factRows) {
    if (r.Region) regions.add(r.Region);
    if (r.Product_Category) categories.add(r.Product_Category);
    if (r.Customer_Segment) segments.add(r.Customer_Segment);
    if (r.Order_Year) years.add(String(r.Order_Year));
    if (r.Year_Month) months.add(r.Year_Month);
    if (r.Delivery_Mode) deliveryModes.add(r.Delivery_Mode);
  }

  return {
    regions: Array.from(regions).sort(),
    categories: Array.from(categories).sort(),
    segments: Array.from(segments).sort(),
    years: Array.from(years).sort(),
    months: Array.from(months).sort(),
    deliveryModes: Array.from(deliveryModes).sort(),
  };
}

export function computeFilteredRetailAnalytics(factRows, filters) {
  const filtered = factRows.filter((row) => {
    if (filters.region !== 'ALL' && row.Region !== filters.region) return false;
    if (filters.category !== 'ALL' && row.Product_Category !== filters.category) return false;
    if (filters.segment !== 'ALL' && row.Customer_Segment !== filters.segment) return false;
    if (filters.year !== 'ALL' && String(row.Order_Year) !== filters.year) return false;
    if (filters.deliveryMode !== 'ALL' && row.Delivery_Mode !== filters.deliveryMode) return false;
    return true;
  });

  const customerSet = new Set();
  let totalUnits = 0;
  let totalGrossSales = 0;
  let totalDiscountAmt = 0;
  let totalNetSales = 0;
  let totalCost = 0;
  let totalProfit = 0;
  let returnedCount = 0;
  let pendingDeliveries = 0;
  let delivDaysSum = 0;
  let delivCount = 0;
  let ratingSum = 0;

  const monthlyMap = new Map();
  const categoryMap = new Map();
  const regionMap = new Map();
  const productMap = new Map();
  const segmentMap = new Map();
  const paymentMap = new Map();

  for (const r of filtered) {
    const qty = Number(r.Quantity || 0);
    const gross = Number(r.Gross_Sales || 0);
    const discAmt = Number(r.Discount_Amount || 0);
    const net = Number(r.Sales || 0);
    const cost = Number(r.Cost || 0);
    const profit = Number(r.Profit || 0);
    const rating = Number(r.Customer_Rating || 0);

    if (r.Customer_ID) customerSet.add(r.Customer_ID);
    totalUnits += qty;
    totalGrossSales += gross;
    totalDiscountAmt += discAmt;
    totalNetSales += net;
    totalCost += cost;
    totalProfit += profit;
    ratingSum += rating;

    if (r.Returned === 'Yes') returnedCount += 1;
    if (!r.Delivery_Date) {
      pendingDeliveries += 1;
    } else if (r.Delivery_Days !== '' && r.Delivery_Days !== null && r.Delivery_Days !== undefined) {
      delivDaysSum += Number(r.Delivery_Days);
      delivCount += 1;
    }

    // Monthly
    const ym = r.Year_Month;
    if (!monthlyMap.has(ym)) {
      monthlyMap.set(ym, { yearMonth: ym, orders: 0, units: 0, netSales: 0, profit: 0 });
    }
    const m = monthlyMap.get(ym);
    m.orders += 1;
    m.units += qty;
    m.netSales += net;
    m.profit += profit;

    // Category
    const cat = r.Product_Category;
    if (!categoryMap.has(cat)) {
      categoryMap.set(cat, { category: cat, orders: 0, units: 0, netSales: 0, profit: 0, grossSales: 0 });
    }
    const c = categoryMap.get(cat);
    c.orders += 1;
    c.units += qty;
    c.grossSales += gross;
    c.netSales += net;
    c.profit += profit;

    // Region
    const reg = r.Region;
    if (!regionMap.has(reg)) {
      regionMap.set(reg, { region: reg, orders: 0, netSales: 0, profit: 0, returned: 0 });
    }
    const g = regionMap.get(reg);
    g.orders += 1;
    g.netSales += net;
    g.profit += profit;
    if (r.Returned === 'Yes') g.returned += 1;

    // Product
    const prodKey = `${r.Product}|||${r.Product_Category}`;
    if (!productMap.has(prodKey)) {
      productMap.set(prodKey, {
        product: r.Product,
        category: r.Product_Category,
        orders: 0,
        units: 0,
        netSales: 0,
        profit: 0,
      });
    }
    const p = productMap.get(prodKey);
    p.orders += 1;
    p.units += qty;
    p.netSales += net;
    p.profit += profit;

    // Segment
    const seg = r.Customer_Segment;
    if (!segmentMap.has(seg)) {
      segmentMap.set(seg, { segment: seg, orders: 0, netSales: 0, profit: 0 });
    }
    const s = segmentMap.get(seg);
    s.orders += 1;
    s.netSales += net;
    s.profit += profit;

    // Payment Method
    const pay = r.Payment_Method;
    if (!paymentMap.has(pay)) {
      paymentMap.set(pay, { method: pay, orders: 0, netSales: 0 });
    }
    const pm = paymentMap.get(pay);
    pm.orders += 1;
    pm.netSales += net;
  }

  const totalTxns = filtered.length;
  const profitMarginPct = totalNetSales > 0 ? (totalProfit * 100.0) / totalNetSales : 0;
  const aov = totalTxns > 0 ? totalNetSales / totalTxns : 0;
  const returnRatePct = totalTxns > 0 ? (returnedCount * 100.0) / totalTxns : 0;
  const avgDeliveryDays = delivCount > 0 ? delivDaysSum / delivCount : 0;
  const avgRating = totalTxns > 0 ? ratingSum / totalTxns : 0;

  const monthlySeries = Array.from(monthlyMap.values())
    .sort((a, b) => a.yearMonth.localeCompare(b.yearMonth))
    .map((m) => ({
      ...m,
      netSalesM: Number((m.netSales / 1e6).toFixed(2)),
      profitM: Number((m.profit / 1e6).toFixed(2)),
    }));

  const categoryRows = Array.from(categoryMap.values())
    .map((c) => ({
      ...c,
      netSalesM: Number((c.netSales / 1e6).toFixed(2)),
      profitM: Number((c.profit / 1e6).toFixed(2)),
      marginPct: c.netSales > 0 ? Number(((c.profit * 100.0) / c.netSales).toFixed(2)) : 0,
      sharePct: totalNetSales > 0 ? Number(((c.netSales * 100.0) / totalNetSales).toFixed(1)) : 0,
    }))
    .sort((a, b) => b.netSales - a.netSales);

  const regionalRows = Array.from(regionMap.values())
    .map((r) => ({
      ...r,
      netSalesM: Number((r.netSales / 1e6).toFixed(2)),
      profitM: Number((r.profit / 1e6).toFixed(2)),
      sharePct: totalNetSales > 0 ? Number(((r.netSales * 100.0) / totalNetSales).toFixed(1)) : 0,
      returnRatePct: r.orders > 0 ? Number(((r.returned * 100.0) / r.orders).toFixed(2)) : 0,
    }))
    .sort((a, b) => b.netSales - a.netSales);

  const topProducts = Array.from(productMap.values())
    .map((p) => ({
      ...p,
      netSalesM: Number((p.netSales / 1e6).toFixed(2)),
      marginPct: p.netSales > 0 ? Number(((p.profit * 100.0) / p.netSales).toFixed(2)) : 0,
    }))
    .sort((a, b) => b.netSales - a.netSales)
    .slice(0, 10);

  const segmentRows = Array.from(segmentMap.values())
    .map((s) => ({
      ...s,
      sharePct: totalNetSales > 0 ? Number(((s.netSales * 100.0) / totalNetSales).toFixed(1)) : 0,
    }))
    .sort((a, b) => b.netSales - a.netSales);

  const paymentRows = Array.from(paymentMap.values())
    .map((p) => ({
      ...p,
      sharePct: totalTxns > 0 ? Number(((p.orders * 100.0) / totalTxns).toFixed(1)) : 0,
    }))
    .sort((a, b) => b.orders - a.orders);

  return {
    summary: {
      totalTxns,
      distinctCustomers: customerSet.size,
      totalUnits,
      totalGrossSales,
      totalDiscountAmt,
      totalNetSales,
      totalCost,
      totalProfit,
      profitMarginPct: Number(profitMarginPct.toFixed(2)),
      aov: Number(aov.toFixed(2)),
      returnRatePct: Number(returnRatePct.toFixed(2)),
      pendingDeliveries,
      avgDeliveryDays: Number(avgDeliveryDays.toFixed(2)),
      avgRating: Number(avgRating.toFixed(2)),
    },
    monthlySeries,
    categoryRows,
    regionalRows,
    topProducts,
    segmentRows,
    paymentRows,
    recentOrders: filtered.slice(0, 12),
  };
}
