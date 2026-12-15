"""
streamlit_app.py
----------------
Interactive Retail Customer Sales Dashboard for Streamlit Community Cloud & local use.
Defaults to the embedded React+Vite Web Portal (app/streamlit_bundle.html) and also
provides a native Plotly analytical view over data/clean/fact_retail_sales.csv.

Author      : Royal Vshishtha (Roll No: 2500321530161)
Institution : HCLTech Career Shaper | 2nd-Year B.Tech Data Analytics

Launch Command:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
BUNDLE_PATH = Path(__file__).resolve().parent / "streamlit_bundle.html"

st.set_page_config(
    page_title="Hospital Admissions & Bed Occupancy Dashboard | Project #14",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data
def load_web_bundle(mtime_ns: int, size_bytes: int) -> str:
    """Read self-contained React+Vite bundle, keyed by file mtime/size for instant cache invalidation."""
    _ = (mtime_ns, size_bytes)
    return BUNDLE_PATH.read_text(encoding="utf-8")


@st.cache_data
def load_retail_fact(mtime_ns: int, size_bytes: int) -> pd.DataFrame:
    _ = (mtime_ns, size_bytes)
    fact_path = CLEAN_DIR / "fact_retail_sales.csv"
    if not fact_path.exists():
        raise FileNotFoundError(
            f"Missing cleaned dataset: {fact_path}. Run src/01_clean_data.py first."
        )
    return pd.read_csv(fact_path)


def render_native_view() -> None:
    st.markdown(
        """
        <style>
            .main-header {
                background: linear-gradient(90deg, #0F243D 0%, #0D5C63 100%);
                padding: 1.15rem 1.5rem;
                border-radius: 10px;
                color: #FFFFFF;
                margin-bottom: 1rem;
            }
            .main-header h1 { margin: 0; font-size: 1.65rem; font-weight: 700; }
            .main-header p { margin: 0.3rem 0 0; font-size: 0.92rem; opacity: 0.92; }
            div[data-testid="stMetric"] {
                background-color: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-left: 4px solid #0D9488;
                padding: 0.75rem 1rem;
                border-radius: 8px;
            }
        </style>
        <div class="main-header">
            <h1>Hospital Admissions &amp; Bed Occupancy Dashboard (Project No. 14)</h1>
            <p>Active Dataset: retail_customer_sales_dataset.csv (USD) | Candidate: Royal Vshishtha (Roll No: 2500321530161)</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        fact_path = CLEAN_DIR / "fact_retail_sales.csv"
        fact_stat = fact_path.stat() if fact_path.exists() else None
        df = load_retail_fact(
            fact_stat.st_mtime_ns if fact_stat else 0,
            fact_stat.st_size if fact_stat else 0,
        )
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()

    st.sidebar.markdown("### 🔍 Analytical Slicers")
    regions = sorted(df["Region"].unique().tolist())
    sel_regions = st.sidebar.multiselect("Region", regions, default=regions)

    cats = sorted(df["Product_Category"].unique().tolist())
    sel_cats = st.sidebar.multiselect("Product Category", cats, default=cats)

    segs = sorted(df["Customer_Segment"].unique().tolist())
    sel_segs = st.sidebar.multiselect("Customer Segment", segs, default=segs)

    years = sorted(df["Order_Year"].astype(str).unique().tolist())
    sel_years = st.sidebar.multiselect("Order Year", years, default=years)

    filtered = df[
        df["Region"].isin(sel_regions)
        & df["Product_Category"].isin(sel_cats)
        & df["Customer_Segment"].isin(sel_segs)
        & df["Order_Year"].astype(str).isin(sel_years)
    ].copy()

    if filtered.empty:
        st.warning("No transactions match the selected filter combination.")
        st.stop()

    net_sales = float(filtered["Sales"].sum())
    profit = float(filtered["Profit"].sum())
    margin_pct = (profit * 100.0 / net_sales) if net_sales else 0.0
    aov = float(filtered["Sales"].mean())
    delivered = filtered["Delivery_Days"].dropna()
    avg_sla = float(delivered.mean()) if not delivered.empty else 0.0
    return_rate = float((filtered["Returned"] == "Yes").mean() * 100.0)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Net Sales", f"${net_sales / 1e6:,.2f}M", f"{len(filtered):,} Clean Orders")
    c2.metric("Total Net Profit", f"${profit / 1e6:,.2f}M", f"{margin_pct:.2f}% Margin")
    c3.metric("Avg Order Value", f"${aov:,.2f}", f"{int(filtered['Quantity'].sum()):,} Units Sold")
    c4.metric("Delivery SLA & Returns", f"{avg_sla:.2f} Days", f"{return_rate:.2f}% Return Rate")

    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("1. Monthly Net Sales & Profit Trend (USD)")
        monthly = (
            filtered.groupby("Year_Month", as_index=False)[["Sales", "Profit"]]
            .sum()
            .sort_values("Year_Month")
        )
        fig_m = go.Figure()
        fig_m.add_bar(x=monthly["Year_Month"], y=monthly["Sales"] / 1e6, name="Net Sales ($M)", marker_color="#0D9488")
        fig_m.add_scatter(x=monthly["Year_Month"], y=monthly["Profit"] / 1e6, name="Net Profit ($M)", line={"color": "#0F172A", "width": 2.5})
        fig_m.update_layout(height=350, margin={"l": 20, "r": 20, "t": 20, "b": 20}, yaxis_title="$ Millions USD")
        st.plotly_chart(fig_m, width="stretch")

    with col_right:
        st.subheader("2. Product Category Revenue & Profit ($M USD)")
        cat_df = (
            filtered.groupby("Product_Category", as_index=False)[["Sales", "Profit"]]
            .sum()
            .sort_values("Sales", ascending=False)
        )
        fig_c = px.bar(
            cat_df,
            x="Product_Category",
            y=["Sales", "Profit"],
            barmode="group",
            color_discrete_sequence=["#0D9488", "#2563EB"],
        )
        fig_c.update_layout(height=350, margin={"l": 20, "r": 20, "t": 20, "b": 20}, yaxis_title="USD ($)")
        st.plotly_chart(fig_c, width="stretch")

    col_r2_l, col_r2_r = st.columns(2)
    with col_r2_l:
        st.subheader("3. Regional Net Sales Share (USD)")
        reg_df = filtered.groupby("Region", as_index=False)[["Sales", "Profit"]].sum().sort_values("Sales", ascending=True)
        fig_r = px.bar(reg_df, y="Region", x="Sales", orientation="h", color_discrete_sequence=["#0D9488"])
        fig_r.update_layout(height=330, margin={"l": 20, "r": 20, "t": 20, "b": 20}, xaxis_title="Net Sales (USD)")
        st.plotly_chart(fig_r, width="stretch")

    with col_r2_r:
        st.subheader("Top 10 Products by Net Sales")
        top_p = (
            filtered.groupby(["Product", "Product_Category"], as_index=False)
            .agg(Orders=("Transaction_ID", "count"), Net_Sales=("Sales", "sum"), Profit=("Profit", "sum"))
            .sort_values("Net_Sales", ascending=False)
            .head(10)
        )
        top_p["Net_Sales"] = top_p["Net_Sales"].map(lambda v: f"${v:,.2f}")
        top_p["Profit"] = top_p["Profit"].map(lambda v: f"${v:,.2f}")
        st.dataframe(top_p, width="stretch", hide_index=True)

    st.caption(
        "Data Source: Reconciled Retail Customer Sales dataset (`data/clean/fact_retail_sales.csv`, "
        "6,985 valid orders from 7,084 raw rows). Author: Royal Vshishtha (Roll No: 2500321530161)."
    )


def main() -> None:
    st.sidebar.markdown("### 🔀 Presentation Mode")
    view_mode = st.sidebar.radio(
        "Select View",
        options=["Full Web Portal (React UI)", "Native Streamlit View"],
        index=0,
    )

    if view_mode == "Full Web Portal (React UI)" and BUNDLE_PATH.exists():
        st.markdown(
            """
            <style>
                header[data-testid="stHeader"] { background: transparent; height: 2.2rem; }
                .block-container { padding: 0 !important; max-width: 100% !important; }
                section[data-testid="stMain"] > div { padding: 0 !important; }
                iframe { border: none !important; display: block !important; width: 100% !important; }
                #MainMenu, footer { visibility: hidden; }
            </style>
            """,
            unsafe_allow_html=True,
        )
        stat = BUNDLE_PATH.stat()
        bundle_html = load_web_bundle(stat.st_mtime_ns, stat.st_size)
        if hasattr(st, "iframe"):
            st.iframe(bundle_html, width="stretch", height=980)
        else:
            components.html(bundle_html, height=980, scrolling=True)
        return

    render_native_view()


if __name__ == "__main__":
    main()
