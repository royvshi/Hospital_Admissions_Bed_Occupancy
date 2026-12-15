r"""
streamlit_app.py
----------------
Stage P11: Interactive Hospital Admissions & Bed Occupancy Streamlit Dashboard.

Installation Instructions:
    1. Activate the project virtual environment:
       Windows PowerShell: .\.venv\Scripts\Activate.ps1
    2. Install dependencies (if not already installed):
       pip install -r requirements.txt

Launch Command:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"
BUNDLE_PATH = Path(__file__).resolve().parent / "streamlit_bundle.html"
REPORT_END = date(2025, 12, 31)


st.set_page_config(
    page_title="Hospital Admissions & Bed Occupancy Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data
def load_web_bundle() -> str:
    return BUNDLE_PATH.read_text(encoding="utf-8")

st.markdown(
    """
    <style>
        .main-header {
            background: linear-gradient(90deg, #1B365D 0%, #0D5C63 100%);
            padding: 1.1rem 1.5rem;
            border-radius: 10px;
            color: #FFFFFF;
            margin-bottom: 1rem;
        }
        .main-header h1 {
            margin: 0;
            font-size: 1.65rem;
            font-weight: 700;
        }
        .main-header p {
            margin: 0.3rem 0 0 0;
            font-size: 0.92rem;
            opacity: 0.92;
        }
        div[data-testid="stMetric"] {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #1B365D;
            padding: 0.75rem 1rem;
            border-radius: 8px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_dashboard_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    required_files = [
        CLEAN_DIR / "departments_clean.csv",
        CLEAN_DIR / "beds_clean.csv",
        CLEAN_DIR / "patients_clean.csv",
        CLEAN_DIR / "admissions_clean.csv",
        CLEAN_DIR / "dim_date.csv",
    ]
    missing = [f.name for f in required_files if not f.exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing cleaned data files: {', '.join(missing)}. "
            "Run src/01_generate_data.py and src/02_clean_data.py first."
        )

    depts = pd.read_csv(CLEAN_DIR / "departments_clean.csv")
    beds = pd.read_csv(CLEAN_DIR / "beds_clean.csv")
    patients = pd.read_csv(CLEAN_DIR / "patients_clean.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    adm = pd.read_csv(CLEAN_DIR / "admissions_clean.csv")

    adm["admission_date_dt"] = pd.to_datetime(adm["admission_date"])
    adm["discharge_date_dt"] = pd.to_datetime(adm["discharge_date"], errors="coerce")
    adm["occ_end_date_dt"] = pd.to_datetime(adm["occ_end_date"])
    adm["admit_month_num"] = adm["admission_date_dt"].dt.month
    adm["admit_year_month"] = adm["admission_date_dt"].dt.strftime("%Y-%m")
    adm["los_days"] = pd.to_numeric(adm["los_days"], errors="coerce")
    adm["bed_days"] = pd.to_numeric(adm["bed_days"], errors="raise").astype(int)

    adm = adm.merge(
        patients[["patient_id", "patient_category", "gender", "age"]],
        on="patient_id",
        how="left",
    )
    dim_date["full_date_dt"] = pd.to_datetime(dim_date["full_date"])
    return depts, beds, patients, dim_date, adm


def expand_daily_occupancy(
    adm_df: pd.DataFrame,
    dates_df: pd.DataFrame,
    operational_beds: int,
) -> pd.DataFrame:
    """Calculate exact daily occupied beds within selected dates and filters."""
    valid_dates = dates_df["full_date_dt"].dt.date.tolist()
    date_set = set(valid_dates)
    daily_beds: dict[date, set[str]] = {d: set() for d in valid_dates}

    for bid, ad_ts, end_ts in zip(adm_df["bed_id"], adm_df["admission_date_dt"], adm_df["occ_end_date_dt"]):
        for cur in pd.date_range(ad_ts, end_ts, freq="D").date:
            if cur in date_set:
                daily_beds[cur].add(bid)

    rows = []
    for _, r in dates_df.iterrows():
        d_obj = r["full_date_dt"].date()
        occ = len(daily_beds[d_obj])
        bor = round((occ / operational_beds) * 100.0, 2) if operational_beds > 0 else 0.0
        rows.append(
            {
                "full_date": r["full_date"],
                "full_date_dt": r["full_date_dt"],
                "year_month": r["year_month"],
                "month_num": int(r["month_num"]),
                "month_short": r["month_short"],
                "day_name": r["day_name"],
                "occupied_beds": occ,
                "available_beds": max(0, operational_beds - occ),
                "operational_beds": operational_beds,
                "daily_bor_pct": bor,
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    st.sidebar.markdown("### 🔀 Presentation Mode")
    view_mode = st.sidebar.radio(
        "Select View",
        options=["Full Web Portal (React UI)", "Native Streamlit View (P11)"],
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
        components.html(load_web_bundle(), height=980, scrolling=True)
        return

    st.markdown(
        """
        <div class="main-header">
            <h1>🏥 Hospital Admissions & Bed Occupancy Dashboard</h1>
            <p>Interactive Healthcare Capacity Analytics | Reporting Period: Jan 1, 2025 – Dec 31, 2025 (Synthetic Dataset)</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        depts, beds, patients, dim_date, adm = load_dashboard_data()
    except Exception as exc:
        st.error(f"Unable to load hospital analytics dataset: {exc}")
        st.stop()

    # --- Sidebar Filters ---
    st.sidebar.header("🔎 Dashboard Filters")

    all_depts = depts["department_name"].tolist()
    selected_depts = st.sidebar.multiselect(
        "Department",
        options=all_depts,
        default=all_depts,
    )

    month_lookup = (
        dim_date[["month_num", "month_name", "year_month"]]
        .drop_duplicates()
        .sort_values("month_num")
    )
    month_options = month_lookup["month_name"].tolist()
    selected_months = st.sidebar.multiselect(
        "Admission Month (2025)",
        options=month_options,
        default=month_options,
    )

    adm_type_options = sorted(adm["admission_type"].unique().tolist())
    selected_types = st.sidebar.multiselect(
        "Admission Type",
        options=adm_type_options,
        default=adm_type_options,
    )

    cat_options = ["Pediatric", "Adult", "Senior"]
    selected_cats = st.sidebar.multiselect(
        "Patient Category",
        options=cat_options,
        default=cat_options,
    )

    if not (selected_depts and selected_months and selected_types and selected_cats):
        st.warning("Please select at least one option in every sidebar filter to view KPIs and charts.")
        st.stop()

    selected_dept_ids = depts[depts["department_name"].isin(selected_depts)]["department_id"].tolist()
    selected_month_nums = month_lookup[month_lookup["month_name"].isin(selected_months)]["month_num"].tolist()

    # Filter calendar dates by selected months
    filtered_dates = dim_date[dim_date["month_num"].isin(selected_month_nums)].sort_values("full_date_dt")

    # Filter admissions by non-date attributes for bed-day/daily expansion across selected months
    adm_attr_filtered = adm[
        adm["department_name"].isin(selected_depts)
        & adm["admission_type"].isin(selected_types)
        & adm["patient_category"].isin(selected_cats)
    ].copy()

    # Admissions whose admission_date falls in selected months (for Admissions & ALOS KPIs)
    adm_filtered = adm_attr_filtered[adm_attr_filtered["admit_month_num"].isin(selected_month_nums)].copy()

    # Operational capacity for selected departments
    sel_beds = beds[beds["department_id"].isin(selected_dept_ids)]
    operational_beds = int((sel_beds["bed_status"] == "Active").sum())
    maintenance_beds = int((sel_beds["bed_status"] == "Maintenance").sum())

    # Compute daily occupancy across selected months
    daily_df = expand_daily_occupancy(adm_attr_filtered, filtered_dates, operational_beds)

    total_admissions = int(len(adm_filtered))
    discharged_filtered = adm_filtered[adm_filtered["admission_status"] == "Discharged"]
    total_discharges = int(len(discharged_filtered))
    currently_admitted = int((adm_attr_filtered["admission_status"] == "Admitted").sum())
    alos = round(float(discharged_filtered["los_days"].mean()), 2) if not discharged_filtered.empty else 0.0

    occupied_bed_days = int(daily_df["occupied_beds"].sum())
    available_bed_days = operational_beds * int(len(filtered_dates))
    bor_pct = round((occupied_bed_days / available_bed_days) * 100.0, 2) if available_bed_days > 0 else 0.0

    # Snapshot bed availability as of 2025-12-31 across selected departments & filters
    open_occupied_beds = int(
        adm_attr_filtered[adm_attr_filtered["admission_status"] == "Admitted"]["bed_id"].nunique()
    )
    available_beds_snapshot = max(0, operational_beds - open_occupied_beds)

    # --- Top 4 KPI Cards (Required by P11) ---
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        label="Total Admissions",
        value=f"{total_admissions:,}",
        delta=f"{total_discharges:,} Discharged",
    )
    col2.metric(
        label="Average Length of Stay (ALOS)",
        value=f"{alos:.2f} days",
        delta=f"{int((adm_filtered['is_same_day_discharge'] == 1).sum())} Same-Day Discharges",
    )
    col3.metric(
        label="Bed Occupancy Rate (BOR)",
        value=f"{bor_pct:.2f}%",
        delta=f"{occupied_bed_days:,} / {available_bed_days:,} bed-days",
    )
    col4.metric(
        label="Available Beds (2025-12-31)",
        value=f"{available_beds_snapshot} / {operational_beds}",
        delta=f"{open_occupied_beds} Occupied | {maintenance_beds} Maint.",
    )

    st.divider()

    # --- Chart 1 & Chart 2 ---
    c_left, c_right = st.columns(2)

    with c_left:
        st.subheader("1. Monthly Admissions & Discharges Trend")
        adm_monthly = (
            adm_filtered.groupby(["admit_month_num", "admit_year_month"], as_index=False)["admission_id"]
            .count()
            .rename(columns={"admit_month_num": "month_num", "admit_year_month": "year_month", "admission_id": "Admissions"})
        )
        disc_in_period = adm_attr_filtered[
            adm_attr_filtered["discharge_date_dt"].notna()
            & adm_attr_filtered["discharge_date_dt"].dt.month.isin(selected_month_nums)
        ].copy()
        disc_in_period["disc_month_num"] = disc_in_period["discharge_date_dt"].dt.month
        disc_monthly = (
            disc_in_period.groupby("disc_month_num", as_index=False)["admission_id"]
            .count()
            .rename(columns={"disc_month_num": "month_num", "admission_id": "Discharges"})
        )

        m_trend = month_lookup[month_lookup["month_num"].isin(selected_month_nums)].merge(
            adm_monthly[["month_num", "Admissions"]], on="month_num", how="left"
        ).merge(
            disc_monthly, on="month_num", how="left"
        ).fillna(0)
        m_trend["Admissions"] = m_trend["Admissions"].astype(int)
        m_trend["Discharges"] = m_trend["Discharges"].astype(int)

        fig_monthly = go.Figure()
        fig_monthly.add_trace(
            go.Scatter(
                x=m_trend["month_name"],
                y=m_trend["Admissions"],
                mode="lines+markers",
                name="Admissions",
                line={"color": "#1B365D", "width": 3},
                marker={"size": 8},
            )
        )
        fig_monthly.add_trace(
            go.Scatter(
                x=m_trend["month_name"],
                y=m_trend["Discharges"],
                mode="lines+markers",
                name="Discharges",
                line={"color": "#008080", "width": 2.5, "dash": "dash"},
                marker={"size": 7},
            )
        )
        fig_monthly.update_layout(
            height=380,
            margin={"l": 20, "r": 20, "t": 20, "b": 20},
            xaxis_title="Month (2025)",
            yaxis_title="Patient Count",
            legend={"orientation": "h", "y": 1.12, "x": 0},
            hovermode="x unified",
        )
        st.plotly_chart(fig_monthly, width="stretch")

    with c_right:
        st.subheader("2. Department-Wise Bed Occupancy Rate (%)")
        dept_rows = []
        n_days_sel = max(1, len(filtered_dates))
        for dname in selected_depts:
            did = depts.loc[depts["department_name"] == dname, "department_id"].iloc[0]
            d_op = int(((beds["department_id"] == did) & (beds["bed_status"] == "Active")).sum())
            d_adm = adm_attr_filtered[adm_attr_filtered["department_id"] == did]
            d_daily = expand_daily_occupancy(d_adm, filtered_dates, d_op)
            d_occ_bd = int(d_daily["occupied_beds"].sum())
            d_avail_bd = d_op * n_days_sel
            d_bor = round((d_occ_bd / d_avail_bd) * 100.0, 2) if d_avail_bd > 0 else 0.0
            dept_rows.append(
                {
                    "Department": dname,
                    "BOR (%)": d_bor,
                    "Operational Beds": d_op,
                    "Occupied Bed-Days": d_occ_bd,
                    "Admissions": int(len(adm_filtered[adm_filtered["department_id"] == did])),
                }
            )
        dept_chart_df = pd.DataFrame(dept_rows).sort_values("BOR (%)", ascending=True)

        fig_dept = px.bar(
            dept_chart_df,
            x="BOR (%)",
            y="Department",
            orientation="h",
            text="BOR (%)",
            hover_data=["Operational Beds", "Occupied Bed-Days", "Admissions"],
            color="BOR (%)",
            color_continuous_scale=["#2B6CB0", "#DD6B20", "#C53030"],
        )
        fig_dept.add_vline(x=85.0, line_dash="dash", line_color="#C53030", annotation_text="85% Peak Threshold")
        fig_dept.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig_dept.update_layout(
            height=380,
            margin={"l": 20, "r": 35, "t": 20, "b": 20},
            xaxis_range=[0, max(105, dept_chart_df["BOR (%)"].max() + 14)],
            coloraxis_showscale=False,
        )
        st.plotly_chart(fig_dept, width="stretch")

    # --- Chart 3: Daily Bed Occupancy Trend ---
    st.subheader("3. Daily Bed Occupancy Trend & Peak-Load Monitoring")
    daily_df["rolling_7d_bor"] = daily_df["daily_bor_pct"].rolling(window=7, min_periods=1).mean().round(2)
    peak_days = daily_df[daily_df["daily_bor_pct"] >= 85.0]

    fig_daily = go.Figure()
    fig_daily.add_trace(
        go.Scatter(
            x=daily_df["full_date_dt"],
            y=daily_df["daily_bor_pct"],
            mode="lines",
            name="Daily BOR (%)",
            line={"color": "#2B6CB0", "width": 1.6},
            fill="tozeroy",
            fillcolor="rgba(43, 108, 176, 0.12)",
            customdata=daily_df[["occupied_beds", "available_beds", "day_name"]],
            hovertemplate="<b>%{x|%Y-%m-%d} (%{customdata[2]})</b><br>BOR: %{y:.2f}%<br>Occupied: %{customdata[0]} beds<br>Available: %{customdata[1]} beds<extra></extra>",
        )
    )
    fig_daily.add_trace(
        go.Scatter(
            x=daily_df["full_date_dt"],
            y=daily_df["rolling_7d_bor"],
            mode="lines",
            name="7-Day Rolling Avg (%)",
            line={"color": "#1B365D", "width": 2.4},
        )
    )
    if not peak_days.empty:
        fig_daily.add_trace(
            go.Scatter(
                x=peak_days["full_date_dt"],
                y=peak_days["daily_bor_pct"],
                mode="markers",
                name=f"Peak-Load Days >=85% ({len(peak_days)})",
                marker={"color": "#C53030", "size": 7},
            )
        )
    fig_daily.add_hline(y=85.0, line_dash="dash", line_color="#C53030", annotation_text="85% Peak Capacity Line")
    fig_daily.update_layout(
        height=390,
        margin={"l": 20, "r": 20, "t": 20, "b": 20},
        xaxis_title="Calendar Date (2025)",
        yaxis_title="Bed Occupancy Rate (%)",
        yaxis_range=[0, min(105, max(95, daily_df["daily_bor_pct"].max() + 10))],
        legend={"orientation": "h", "y": 1.12, "x": 0},
    )
    st.plotly_chart(fig_daily, width="stretch")

    # --- Data Explorer & Audit Tab ---
    with st.expander("📋 View Filtered Admissions Sample & Peak-Load Days"):
        tab1, tab2 = st.tabs(["Top Peak-Load Days", "Admissions Records (Top 100)"])
        with tab1:
            st.dataframe(
                daily_df.sort_values(["occupied_beds", "full_date"], ascending=[False, True])
                .head(15)[["full_date", "day_name", "occupied_beds", "available_beds", "operational_beds", "daily_bor_pct"]],
                width="stretch",
                hide_index=True,
            )
        with tab2:
            display_cols = [
                "admission_id", "patient_id", "patient_category", "department_name",
                "bed_id", "admission_date", "discharge_date", "admission_type",
                "admission_status", "los_days", "bed_days", "primary_diagnosis",
            ]
            st.dataframe(adm_filtered[display_cols].head(100), width="stretch", hide_index=True)

    st.caption(
        "Data Source: Controlled synthetic hospital dataset (`data/clean/`, fixed seed 42, CY 2025) "
        "generated for B.Tech Data Analytics Project No. 14. Operational denominator excludes 5 beds in Maintenance."
    )


if __name__ == "__main__":
    main()
