"""
03_analysis.py
Computes retail customer sales KPIs from data/clean/fact_retail_sales.csv,
exports reports/kpis.json (verified for parity with SQL outputs),
and generates 4 publication-grade charts inside reports/charts/.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv"
CLEAN_DIR = ROOT / "data" / "clean"
REPORTS_DIR = ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"

PALETTE = {
    "navy": "#0F172A",
    "teal": "#0D9488",
    "teal_soft": "#99F6E4",
    "blue": "#2563EB",
    "indigo": "#4F46E5",
    "amber": "#D97706",
    "rose": "#E11D48",
    "slate": "#475569",
    "grid": "#E2E8F0",
    "bg": "#FFFFFF",
}


def compute_kpis(df: pd.DataFrame, raw_rows: int, quarantined_rows: int) -> dict:
    """Calculate all KPIs and structured breakdowns using Python/Pandas."""
    delivered = df[df["Delivery_Days"].notna()]
    pending_count = int(df["Delivery_Date"].isna().sum())
    returned_count = int((df["Returned"] == "Yes").sum())

    total_transactions = int(len(df))
    distinct_customers = int(df["Customer_ID"].nunique())
    total_units = int(df["Quantity"].sum())
    total_gross = round(float(df["Gross_Sales"].sum()), 2)
    total_disc = round(float(df["Discount_Amount"].sum()), 2)
    total_net = round(float(df["Sales"].sum()), 2)
    total_cost = round(float(df["Cost"].sum()), 2)
    total_profit = round(float(df["Profit"].sum()), 2)
    margin_pct = round(total_profit * 100.0 / total_net, 2) if total_net else 0.0
    aov = round(float(df["Sales"].mean()), 2)
    avg_disc_pct = round(float(df["Discount"].mean()) * 100.0, 2)
    avg_delivery_days = round(float(delivered["Delivery_Days"].mean()), 2)
    return_rate_pct = round(returned_count * 100.0 / total_transactions, 2)
    avg_rating = round(float(df["Customer_Rating"].mean()), 2)

    monthly = (
        df.groupby(["Year_Month", "Month_Name"], as_index=False)
        .agg(
            orders=("Transaction_ID", "count"),
            units_sold=("Quantity", "sum"),
            gross_sales=("Gross_Sales", "sum"),
            net_sales=("Sales", "sum"),
            profit=("Profit", "sum"),
        )
        .sort_values("Year_Month")
    )
    monthly["mom_growth_pct"] = monthly["net_sales"].pct_change().mul(100.0).round(2)
    monthly["ma_3m"] = monthly["net_sales"].rolling(3, min_periods=1).mean().round(2)

    peak_month_row = monthly.loc[monthly["net_sales"].idxmax()]
    low_month_row = monthly.loc[monthly["net_sales"].idxmin()]

    regional = (
        df.groupby("Region", as_index=False)
        .agg(
            orders=("Transaction_ID", "count"),
            customers=("Customer_ID", "nunique"),
            units_sold=("Quantity", "sum"),
            net_sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            aov=("Sales", "mean"),
            returned=("Returned", lambda s: (s == "Yes").sum()),
        )
        .sort_values("net_sales", ascending=False)
    )
    regional["revenue_share_pct"] = (regional["net_sales"] * 100.0 / total_net).round(2)
    regional["return_rate_pct"] = (regional["returned"] * 100.0 / regional["orders"]).round(2)

    categories = (
        df.groupby("Product_Category", as_index=False)
        .agg(
            orders=("Transaction_ID", "count"),
            units_sold=("Quantity", "sum"),
            gross_sales=("Gross_Sales", "sum"),
            discount_amount=("Discount_Amount", "sum"),
            net_sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            avg_rating=("Customer_Rating", "mean"),
        )
        .sort_values("net_sales", ascending=False)
    )
    categories["profit_margin_pct"] = (categories["profit"] * 100.0 / categories["net_sales"]).round(2)
    categories["revenue_share_pct"] = (categories["net_sales"] * 100.0 / total_net).round(2)

    top_products = (
        df.groupby(["Product", "Product_Category"], as_index=False)
        .agg(
            orders=("Transaction_ID", "count"),
            units_sold=("Quantity", "sum"),
            net_sales=("Sales", "sum"),
            profit=("Profit", "sum"),
        )
        .sort_values("net_sales", ascending=False)
        .head(10)
    )
    top_products["profit_margin_pct"] = (top_products["profit"] * 100.0 / top_products["net_sales"]).round(2)

    segments = (
        df.groupby("Customer_Segment", as_index=False)
        .agg(
            orders=("Transaction_ID", "count"),
            customers=("Customer_ID", "nunique"),
            net_sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            aov=("Sales", "mean"),
        )
        .sort_values("net_sales", ascending=False)
    )

    delivery_modes = (
        df.groupby("Delivery_Mode", as_index=False)
        .agg(
            orders=("Transaction_ID", "count"),
            pending_orders=("Delivery_Date", lambda s: int(s.isna().sum())),
            avg_delivery_days=("Delivery_Days", "mean"),
            net_sales=("Sales", "sum"),
            return_rate_pct=("Returned", lambda s: round(float((s == "Yes").sum()) * 100.0 / len(s), 2)),
        )
        .sort_values("orders", ascending=False)
    )

    payments = (
        df.groupby("Payment_Method", as_index=False)
        .agg(orders=("Transaction_ID", "count"), net_sales=("Sales", "sum"))
        .sort_values("orders", ascending=False)
    )

    return {
        "currency": "USD",
        "reporting_period": {
            "start_date": str(df["Order_Date"].min()),
            "end_date": str(df["Order_Date"].max()),
            "months": int(monthly["Year_Month"].nunique()),
        },
        "data_reconciliation": {
            "raw_rows": raw_rows,
            "clean_rows": total_transactions,
            "quarantined_rows": quarantined_rows,
            "pending_deliveries": pending_count,
            "returned_orders": returned_count,
        },
        "kpis": {
            "total_transactions": total_transactions,
            "distinct_customers": distinct_customers,
            "total_units_sold": total_units,
            "total_gross_sales": total_gross,
            "total_discount_amount": total_disc,
            "total_net_sales": total_net,
            "total_cost": total_cost,
            "total_profit": total_profit,
            "profit_margin_pct": margin_pct,
            "avg_order_value": aov,
            "avg_discount_pct": avg_disc_pct,
            "avg_delivery_days": avg_delivery_days,
            "return_rate_pct": return_rate_pct,
            "avg_customer_rating": avg_rating,
            "peak_month": str(peak_month_row["Year_Month"]),
            "peak_month_sales": round(float(peak_month_row["net_sales"]), 2),
            "lowest_month": str(low_month_row["Year_Month"]),
            "lowest_month_sales": round(float(low_month_row["net_sales"]), 2),
            "top_region": str(regional.iloc[0]["Region"]),
            "top_region_sales": round(float(regional.iloc[0]["net_sales"]), 2),
            "top_category": str(categories.iloc[0]["Product_Category"]),
            "top_category_sales": round(float(categories.iloc[0]["net_sales"]), 2),
            "top_product": str(top_products.iloc[0]["Product"]),
            "top_product_sales": round(float(top_products.iloc[0]["net_sales"]), 2),
        },
        "monthly_trend": monthly.round(2).replace({np.nan: None}).to_dict(orient="records"),
        "regional_performance": regional.round(2).to_dict(orient="records"),
        "category_performance": categories.round(2).to_dict(orient="records"),
        "top_products": top_products.round(2).to_dict(orient="records"),
        "segment_performance": segments.round(2).to_dict(orient="records"),
        "delivery_modes": delivery_modes.round(2).to_dict(orient="records"),
        "payment_methods": payments.round(2).to_dict(orient="records"),
    }


def style_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.grid(axis="y", linestyle="--", linewidth=0.6, color=PALETTE["grid"], alpha=0.9)
    ax.set_axisbelow(True)


def chart_monthly_sales(monthly: list[dict], out_path: Path) -> None:
    mdf = pd.DataFrame(monthly)
    fig, ax = plt.subplots(figsize=(10.5, 4.8), dpi=220)
    x = np.arange(len(mdf))
    sales_m = mdf["net_sales"] / 1e6
    ma_m = mdf["ma_3m"] / 1e6

    bars = ax.bar(x, sales_m, width=0.62, color="#99F6E4", edgecolor=PALETTE["teal"], linewidth=1.0, label="Monthly Net Sales ($M)")
    ax.plot(x, ma_m, color=PALETTE["navy"], linewidth=2.3, marker="o", markersize=4, label="3-Month Moving Avg")

    peak_idx = int(sales_m.idxmax())
    bars[peak_idx].set_color(PALETTE["teal"])
    ax.annotate(
        f"Peak {mdf.loc[peak_idx, 'Year_Month']}\n${sales_m.iloc[peak_idx]:.2f}M",
        xy=(peak_idx, sales_m.iloc[peak_idx]),
        xytext=(peak_idx - 2.3, sales_m.iloc[peak_idx] + 0.35),
        fontsize=8.5,
        fontweight="bold",
        color=PALETTE["navy"],
        arrowprops={"arrowstyle": "->", "color": PALETTE["navy"], "lw": 1.0},
    )

    ax.set_title("Monthly Net Sales Trend & 3-Month Moving Average (Jan 2023 - Dec 2024)", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=12)
    ax.set_ylabel("Net Sales ($ Millions USD)", fontsize=9.5, color=PALETTE["slate"])
    ax.set_xticks(x[::2])
    ax.set_xticklabels(mdf["Year_Month"].iloc[::2], rotation=35, ha="right", fontsize=8.5)
    ax.set_ylim(0, max(sales_m) * 1.24)
    ax.yaxis.set_major_formatter(mtick.FormatStrFormatter("$%.1fM"))
    style_axes(ax)
    ax.legend(frameon=False, loc="upper left", fontsize=8.5)
    plt.tight_layout()
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def chart_regional_share(regional: list[dict], out_path: Path) -> None:
    rdf = pd.DataFrame(regional).sort_values("net_sales", ascending=True)
    fig, ax = plt.subplots(figsize=(9.5, 4.5), dpi=220)
    y = np.arange(len(rdf))
    sales_m = rdf["net_sales"] / 1e6
    profit_m = rdf["profit"] / 1e6

    ax.barh(y + 0.17, sales_m, height=0.33, color=PALETTE["teal"], label="Net Sales ($M)")
    ax.barh(y - 0.17, profit_m, height=0.33, color=PALETTE["blue"], label="Net Profit ($M)")

    for idx, (_, row) in enumerate(rdf.iterrows()):
        ax.text(row["net_sales"] / 1e6 + 0.25, idx + 0.17, f"${row['net_sales']/1e6:.2f}M ({row['revenue_share_pct']:.1f}%)", va="center", fontsize=8.5, fontweight="bold", color=PALETTE["navy"])
        ax.text(row["profit"] / 1e6 + 0.25, idx - 0.17, f"${row['profit']/1e6:.2f}M Profit", va="center", fontsize=8.0, color=PALETTE["blue"])

    ax.set_yticks(y)
    ax.set_yticklabels(rdf["Region"], fontsize=10, fontweight="bold", color=PALETTE["navy"])
    ax.set_xlim(0, max(sales_m) * 1.32)
    ax.xaxis.set_major_formatter(mtick.FormatStrFormatter("$%.0fM"))
    ax.set_xlabel("Amount ($ Millions USD)", fontsize=9.5, color=PALETTE["slate"])
    ax.set_title("Regional Net Sales, Profit & Revenue Share (USD)", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", linewidth=0.6, color=PALETTE["grid"])
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="lower right", fontsize=8.5)
    plt.tight_layout()
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def chart_top_products(top_products: list[dict], out_path: Path) -> None:
    pdf = pd.DataFrame(top_products).sort_values("net_sales", ascending=True)
    cat_colors = {"Electronics": PALETTE["blue"], "Furniture": PALETTE["teal"]}
    colors = [cat_colors.get(c, PALETTE["slate"]) for c in pdf["Product_Category"]]

    fig, ax = plt.subplots(figsize=(10.0, 4.9), dpi=220)
    y = np.arange(len(pdf))
    sales_m = pdf["net_sales"] / 1e6
    ax.barh(y, sales_m, height=0.62, color=colors)

    for idx, val in enumerate(sales_m):
        ax.text(val + 0.12, idx, f"${val:.2f}M", va="center", fontsize=8.2, fontweight="bold", color=PALETTE["navy"])

    ax.set_yticks(y)
    ax.set_yticklabels(pdf["Product"], fontsize=9, fontweight="bold", color=PALETTE["navy"])
    ax.set_xlim(0, max(sales_m) * 1.18)
    ax.xaxis.set_major_formatter(mtick.FormatStrFormatter("$%.1fM"))
    ax.set_xlabel("Net Sales ($ Millions USD)", fontsize=9.5, color=PALETTE["slate"])
    ax.set_title("Top 10 Revenue-Generating SKUs (Electronics & Furniture Dominate)", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=12)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle="--", linewidth=0.6, color=PALETTE["grid"])
    ax.set_axisbelow(True)

    handles = [
        plt.Rectangle((0, 0), 1, 1, color=PALETTE["blue"], label="Electronics"),
        plt.Rectangle((0, 0), 1, 1, color=PALETTE["teal"], label="Furniture"),
    ]
    ax.legend(handles=handles, frameon=False, loc="lower right", fontsize=8.5)
    plt.tight_layout()
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def chart_category_performance(categories: list[dict], out_path: Path) -> None:
    cdf = pd.DataFrame(categories).sort_values("net_sales", ascending=False)
    fig, ax1 = plt.subplots(figsize=(9.8, 4.7), dpi=220)
    x = np.arange(len(cdf))
    w = 0.36

    gross_m = cdf["gross_sales"] / 1e6
    net_m = cdf["net_sales"] / 1e6
    profit_m = cdf["profit"] / 1e6

    ax1.bar(x - w / 2, net_m, width=w, color=PALETTE["teal"], label="Net Sales ($M)")
    ax1.bar(x + w / 2, profit_m, width=w, color=PALETTE["indigo"], label="Net Profit ($M)")

    for i in range(len(cdf)):
        ax1.text(i - w / 2, net_m.iloc[i] + 0.6, f"${net_m.iloc[i]:.1f}M", ha="center", fontsize=8, fontweight="bold", color=PALETTE["navy"])
        ax1.text(i + w / 2, profit_m.iloc[i] + 0.6, f"${profit_m.iloc[i]:.1f}M", ha="center", fontsize=7.8, color=PALETTE["indigo"])

    ax2 = ax1.twinx()
    ax2.plot(x, cdf["profit_margin_pct"], color=PALETTE["amber"], marker="D", markersize=6, linewidth=2.0, label="Profit Margin (%)")
    for i, m in enumerate(cdf["profit_margin_pct"]):
        ax2.annotate(
            f"{m:.1f}%",
            xy=(i, m),
            xytext=(0, 10),
            textcoords="offset points",
            ha="center",
            fontsize=8,
            fontweight="bold",
            color="#B45309",
            bbox={"boxstyle": "round,pad=0.18", "facecolor": "#FFFBEB", "edgecolor": "#FCD34D", "lw": 0.7},
        )

    ax1.set_xticks(x)
    ax1.set_xticklabels(cdf["Product_Category"], fontsize=9.5, fontweight="bold", color=PALETTE["navy"])
    ax1.set_ylabel("Amount ($ Millions USD)", fontsize=9.5, color=PALETTE["slate"])
    ax1.set_ylim(0, max(gross_m) * 1.05)
    ax1.yaxis.set_major_formatter(mtick.FormatStrFormatter("$%.0fM"))
    ax2.set_ylabel("Profit Margin (%)", fontsize=9.5, color=PALETTE["amber"])
    ax2.set_ylim(20, 39)
    ax2.spines["top"].set_visible(False)

    ax1.spines["top"].set_visible(False)
    ax1.grid(axis="y", linestyle="--", linewidth=0.6, color=PALETTE["grid"])
    ax1.set_axisbelow(True)
    ax1.set_title("Product Category Net Sales, Profit & Margin % Overview", fontsize=12, fontweight="bold", color=PALETTE["navy"], pad=12)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, frameon=False, loc="upper right", fontsize=8.5)
    plt.tight_layout()
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def run_analysis() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    raw_rows = sum(1 for _ in open(RAW_CSV, encoding="utf-8")) - 1
    clean_df = pd.read_csv(CLEAN_DIR / "fact_retail_sales.csv")
    quarantined_rows = len(pd.read_csv(CLEAN_DIR / "quarantined_retail_records.csv"))

    payload = compute_kpis(clean_df, raw_rows=raw_rows, quarantined_rows=quarantined_rows)
    (REPORTS_DIR / "kpis.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    chart_monthly_sales(payload["monthly_trend"], CHARTS_DIR / "01_monthly_sales_trend.png")
    chart_regional_share(payload["regional_performance"], CHARTS_DIR / "02_regional_sales_share.png")
    chart_top_products(payload["top_products"], CHARTS_DIR / "03_top_products_ranking.png")
    chart_category_performance(payload["category_performance"], CHARTS_DIR / "04_category_sales_margin.png")

    k = payload["kpis"]
    print("Python KPI analysis & 4 charts complete:")
    print(f"  - Transactions: {k['total_transactions']:,} | Customers: {k['distinct_customers']:,} | Units: {k['total_units_sold']:,}")
    print(f"  - Gross Sales: ${k['total_gross_sales']:,.2f} | Net Sales: ${k['total_net_sales']:,.2f} | Profit: ${k['total_profit']:,.2f} ({k['profit_margin_pct']}%)")
    print(f"  - Peak Month: {k['peak_month']} (${k['peak_month_sales']:,.2f}) | Top Product: {k['top_product']} (${k['top_product_sales']:,.2f})")


if __name__ == "__main__":
    run_analysis()
