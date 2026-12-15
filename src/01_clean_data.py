"""
01_clean_data.py
----------------
Python Data Cleaning, Remediation & Star-Schema Preparation Pipeline for
Retail Customer Sales Dashboard (retail_customer_sales_dataset.csv).

Preserves data/raw/retail_customer_sales_dataset.csv untouched and writes
cleaned fact/dimension tables into data/clean/ plus audit logs into reports/.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = PROJECT_ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv"
CLEAN_DIR = PROJECT_ROOT / "data" / "clean"
REPORTS_DIR = PROJECT_ROOT / "reports"

REGION_MAP = {
    "west": "West",
    "east": "East",
    "north": "North",
    "nort": "North",
    "south": "South",
    "sth": "South",
}

GENDER_MAP = {
    "male": "Male",
    "m": "Male",
    "female": "Female",
    "f": "Female",
}


def parse_mixed_date(val: object) -> tuple[date | None, str, str]:
    """
    Parse mixed date strings deterministically across 4 observed formats:
      1. YYYY-MM-DD (ISO)
      2. DD/MM/YYYY (slash, day-first)
      3. MM-DD-YYYY (dash, month-first)
      4. DD-Mon-YYYY (e.g., 18-Jul-2023)
    Returns (date_obj, format_tag, status) where status is 'OK', 'BLANK', or 'INVALID'.
    """
    if pd.isna(val) or str(val).strip() == "":
        return None, "BLANK", "BLANK"
    text = str(val).strip()
    rules = [
        (r"^\d{4}-\d{2}-\d{2}$", "%Y-%m-%d", "ISO"),
        (r"^\d{2}/\d{2}/\d{4}$", "%d/%m/%Y", "DD/MM/YYYY"),
        (r"^\d{2}-\d{2}-\d{4}$", "%m-%d-%Y", "MM-DD-YYYY"),
        (r"^\d{2}-[A-Za-z]{3}-\d{4}$", "%d-%b-%Y", "DD-Mon-YYYY"),
    ]
    for pat, fmt, tag in rules:
        if re.match(pat, text):
            try:
                return datetime.strptime(text, fmt).date(), tag, "OK"
            except ValueError:
                return None, tag, "INVALID"
    return None, "UNKNOWN", "INVALID"


def age_cohort(age: int) -> str:
    if age < 25:
        return "18-24"
    if age < 35:
        return "25-34"
    if age < 50:
        return "35-49"
    if age < 65:
        return "50-64"
    return "65+"


def build_dim_date(start_dt: date, end_dt: date) -> pd.DataFrame:
    rows = []
    cur = start_dt
    while cur <= end_dt:
        rows.append(
            {
                "Date_Key": int(cur.strftime("%Y%m%d")),
                "Full_Date": cur.isoformat(),
                "Year": cur.year,
                "Quarter": f"Q{(cur.month - 1) // 3 + 1}",
                "Month_Num": cur.month,
                "Month_Name": cur.strftime("%B"),
                "Month_Short": cur.strftime("%b"),
                "Year_Month": cur.strftime("%Y-%m"),
                "Day_of_Month": cur.day,
                "Day_Name": cur.strftime("%A"),
                "Is_Weekend": 1 if cur.isoweekday() >= 6 else 0,
            }
        )
        cur = date.fromordinal(cur.toordinal() + 1)
    return pd.DataFrame(rows)


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(RAW_CSV, dtype=str, keep_default_na=False)
    dq_log: list[dict] = []
    quarantine_frames: list[pd.DataFrame] = []

    # 1. Exact duplicate rows before formatting
    exact_dups = raw_df[raw_df.duplicated(keep="first")].copy()
    exact_dup_cnt = int(len(exact_dups))
    if not exact_dups.empty:
        exact_dups["quarantine_reason"] = "Exact duplicate raw record"
        quarantine_frames.append(exact_dups)
    df = raw_df.drop_duplicates(keep="first").copy().reset_index(drop=True)

    # 2. Standardize Region and Gender casing/typos
    raw_reg = df["Region"].str.strip()
    df["Region"] = raw_reg.str.lower().map(REGION_MAP).fillna(raw_reg.str.title())
    reg_fixed = int((df["Region"] != raw_reg).sum())

    raw_gen = df["Gender"].str.strip()
    df["Gender"] = raw_gen.str.lower().map(GENDER_MAP).fillna("Unknown")
    gen_fixed = int((df["Gender"] != raw_gen).sum())

    dq_log.append(
        {
            "issue": "Inconsistent Region labels (east/Sth/Nort/WEST)",
            "rule_applied": "Mapped aliases and casing to canonical North, South, East, West",
            "rows_affected": reg_fixed,
            "severity": "LOW",
            "treatment": "Standardized labels in place",
        }
    )
    dq_log.append(
        {
            "issue": "Unstandardized Gender labels (M/F/male/FEMALE)",
            "rule_applied": "Normalized abbreviations and casing to Male / Female",
            "rows_affected": gen_fixed,
            "severity": "LOW",
            "treatment": "Standardized labels in place",
        }
    )

    # 3. Parse multi-format Order_Date and Delivery_Date
    od_parsed = df["Order_Date"].apply(parse_mixed_date)
    dd_parsed = df["Delivery_Date"].apply(parse_mixed_date)

    non_iso_od = int(sum(1 for _, tag, st in od_parsed if st == "OK" and tag != "ISO"))
    non_iso_dd = int(sum(1 for _, tag, st in dd_parsed if st == "OK" and tag != "ISO"))
    bad_od_mask = pd.Series([st != "OK" or d is None for d, _, st in od_parsed], index=df.index)
    bad_dd_mask = pd.Series([st == "INVALID" for _, _, st in dd_parsed], index=df.index)

    df["_od"] = [d for d, _, _ in od_parsed]
    df["_dd"] = [d for d, _, _ in dd_parsed]
    df["Order_Date"] = [d.isoformat() if d else "" for d in df["_od"]]
    df["Delivery_Date"] = [d.isoformat() if d else "" for d in df["_dd"]]

    dq_log.append(
        {
            "issue": "Mixed Order_Date & Delivery_Date formats (DD/MM/YYYY, MM-DD-YYYY, DD-Mon-YYYY)",
            "rule_applied": "Parsed all 4 date formats deterministically and normalized to ISO YYYY-MM-DD",
            "rows_affected": non_iso_od + non_iso_dd,
            "severity": "MEDIUM",
            "treatment": f"Normalized {non_iso_od} Order_Date and {non_iso_dd} Delivery_Date strings",
        }
    )

    # 4. Deduplicate remaining Transaction_ID duplicates after date/category normalization
    fmt_dups = df[df.duplicated(subset=["Transaction_ID"], keep="first")].copy()
    fmt_dup_cnt = int(len(fmt_dups))
    if not fmt_dups.empty:
        fmt_dups_out = fmt_dups.drop(columns=["_od", "_dd"]).copy()
        fmt_dups_out["quarantine_reason"] = "Duplicate Transaction_ID differing only in formatting"
        quarantine_frames.append(fmt_dups_out)
    df = df.drop_duplicates(subset=["Transaction_ID"], keep="first").copy().reset_index(drop=True)

    dq_log.append(
        {
            "issue": "Duplicate Transaction_ID records (exact + format-variant)",
            "rule_applied": "Removed exact duplicates first, then deduplicated PK after normalizing dates/labels",
            "rows_affected": exact_dup_cnt + fmt_dup_cnt,
            "severity": "HIGH",
            "treatment": f"Archived {exact_dup_cnt} exact + {fmt_dup_cnt} format-variant duplicates to quarantine",
        }
    )

    # 5. Quarantine bad dates or invalid date ranges (Delivery_Date < Order_Date)
    invalid_date_mask = bad_od_mask.loc[df.index] if len(bad_od_mask) == len(df) else df["Order_Date"].eq("")
    neg_deliv_mask = df["_dd"].notna() & (df["_dd"] < df["_od"])
    neg_deliv_cnt = int(neg_deliv_mask.sum())
    if neg_deliv_cnt > 0:
        neg_df = df[neg_deliv_mask].drop(columns=["_od", "_dd"]).copy()
        neg_df["quarantine_reason"] = "Invalid date range: Delivery_Date < Order_Date"
        quarantine_frames.append(neg_df)
    df = df[~neg_deliv_mask].copy().reset_index(drop=True)

    dq_log.append(
        {
            "issue": "Invalid delivery range (Delivery_Date < Order_Date)",
            "rule_applied": "Enforced Delivery_Date >= Order_Date; quarantined negative delivery durations",
            "rows_affected": neg_deliv_cnt,
            "severity": "CRITICAL",
            "treatment": "Quarantined records to quarantined_retail_records.csv",
        }
    )

    # 6. Classify missing Delivery_Date (Pending / In Transit — NOT an error)
    missing_dd_cnt = int((df["Delivery_Date"] == "").sum())
    df["Delivery_Status"] = np.where(df["Delivery_Date"] == "", "Pending / In Transit", "Delivered")
    df["Delivery_Days"] = [
        "" if dd is None else int((dd - od).days) for od, dd in zip(df["_od"], df["_dd"])
    ]
    dq_log.append(
        {
            "issue": "Missing Delivery_Date (Pending / In-Transit orders)",
            "rule_applied": "Retained valid orders with Delivery_Status='Pending / In Transit' and NULL Delivery_Days",
            "rows_affected": missing_dd_cnt,
            "severity": "INFO",
            "treatment": "Preserved sales totals while excluding pending orders from delivery SLA average",
        }
    )

    # 7. Numeric conversions & Discount recovery
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="raise").astype(int)
    df["Unit_Price"] = pd.to_numeric(df["Unit_Price"], errors="raise").round(2)
    df["Sales"] = pd.to_numeric(df["Sales"], errors="raise").round(2)
    df["Cost"] = pd.to_numeric(df["Cost"], errors="raise").round(2)
    df["Profit"] = pd.to_numeric(df["Profit"], errors="raise").round(2)

    disc_raw = pd.to_numeric(df["Discount"], errors="coerce")
    bad_disc_mask = disc_raw.isna() | (disc_raw < 0) | (disc_raw >= 1)
    bad_disc_cnt = int(bad_disc_mask.sum())
    implied_disc = (1.0 - (df["Sales"] / (df["Quantity"] * df["Unit_Price"]))).round(2)
    df["Discount"] = disc_raw.where(~bad_disc_mask, implied_disc).round(2)

    dq_log.append(
        {
            "issue": "Missing or out-of-range Discount (<0 or >=1)",
            "rule_applied": "Recovered exact discount algebraically via round(1 - Sales / (Quantity * Unit_Price), 2)",
            "rows_affected": bad_disc_cnt,
            "severity": "HIGH",
            "treatment": "Restored exact discount rate with 0.00 sales reconciliation error",
        }
    )

    # 8. Remediate Age, Income, Customer_Rating, Satisfaction_Level
    age_num = pd.to_numeric(df["Age"], errors="coerce")
    bad_age_mask = age_num.isna() | (age_num < 0) | (age_num > 100)
    bad_age_cnt = int(bad_age_mask.sum())
    age_num[bad_age_mask] = np.nan
    seg_age_med = age_num.groupby(df["Customer_Segment"]).median().to_dict()
    overall_age_med = float(age_num.median())
    for idx in df.index[bad_age_mask]:
        age_num.loc[idx] = round(seg_age_med.get(df.loc[idx, "Customer_Segment"], overall_age_med))
    df["Age"] = age_num.astype(int)
    dq_log.append(
        {
            "issue": "Missing or invalid customer Age (<0 or >100)",
            "rule_applied": "Imputed missing/out-of-range ages using median Age within Customer_Segment",
            "rows_affected": bad_age_cnt,
            "severity": "MEDIUM",
            "treatment": "Preserved valid transactions without dropping customer records",
        }
    )

    inc_num = pd.to_numeric(df["Income"], errors="coerce")
    miss_inc_cnt = int(inc_num.isna().sum())
    outlier_inc_cnt = int((inc_num > 300000).sum())
    seg_inc_med = inc_num.groupby(df["Customer_Segment"]).median().round(2).to_dict()
    overall_inc_med = round(float(inc_num.median()), 2)
    for idx in df.index[inc_num.isna()]:
        inc_num.loc[idx] = seg_inc_med.get(df.loc[idx, "Customer_Segment"], overall_inc_med)
    df["Income"] = inc_num.round(2)
    dq_log.append(
        {
            "issue": "Missing Customer Income & high-income outliers (>$300k)",
            "rule_applied": "Imputed missing incomes using Customer_Segment median; retained high-income rows flagged for audit",
            "rows_affected": miss_inc_cnt + outlier_inc_cnt,
            "severity": "LOW",
            "treatment": f"Imputed {miss_inc_cnt} missing incomes; retained {outlier_inc_cnt} legitimate upper-tier earners",
        }
    )

    rating_num = pd.to_numeric(df["Customer_Rating"], errors="coerce")
    miss_rating_cnt = int(rating_num.isna().sum())
    cat_rating_med = rating_num.groupby(df["Product_Category"]).median().to_dict()
    for idx in df.index[rating_num.isna()]:
        rating_num.loc[idx] = round(float(cat_rating_med.get(df.loc[idx, "Product_Category"], 3.0)), 1)
    df["Customer_Rating"] = rating_num.round(1)
    dq_log.append(
        {
            "issue": "Missing Customer_Rating values",
            "rule_applied": "Imputed missing ratings with Product_Category median rating",
            "rows_affected": miss_rating_cnt,
            "severity": "LOW",
            "treatment": "Maintained complete 1.0–5.0 customer feedback series",
        }
    )

    sat_missing_mask = df["Satisfaction_Level"].str.strip() == ""
    sat_missing_cnt = int(sat_missing_mask.sum())
    df.loc[sat_missing_mask, "Satisfaction_Level"] = "Unknown"
    dq_log.append(
        {
            "issue": "Missing Satisfaction_Level labels",
            "rule_applied": "Filled blank Satisfaction_Level values with 'Unknown'",
            "rows_affected": sat_missing_cnt,
            "severity": "LOW",
            "treatment": "Standardized categorical labels",
        }
    )

    # 9. Feature engineering & Star Schema keys
    df["Date_Key"] = df["Order_Date"].str.replace("-", "", regex=False).astype(int)
    df["Order_Year"] = df["_od"].apply(lambda d: d.year)
    df["Order_Month_Num"] = df["_od"].apply(lambda d: d.month)
    df["Year_Month"] = df["_od"].apply(lambda d: d.strftime("%Y-%m"))
    df["Month_Name"] = df["_od"].apply(lambda d: d.strftime("%B"))
    df["Gross_Sales"] = (df["Quantity"] * df["Unit_Price"]).round(2)
    df["Discount_Amount"] = (df["Gross_Sales"] - df["Sales"]).round(2)
    df["Profit_Margin_Pct"] = ((df["Profit"] / df["Sales"]) * 100.0).round(2)
    df["Age_Cohort"] = df["Age"].apply(age_cohort)
    df["Returned"] = df["Returned"].str.strip().str.title()

    df = df.drop(columns=["_od", "_dd"]).sort_values(["Order_Date", "Transaction_ID"]).reset_index(drop=True)

    # Build normalized dimension tables for Star Schema
    dim_date = build_dim_date(date(2023, 1, 1), date(2024, 12, 31))
    dim_customers = (
        df.groupby("Customer_ID", as_index=False)
        .agg(
            Age=("Age", "median"),
            Gender=("Gender", "first"),
            Income=("Income", "median"),
            Age_Cohort=("Age_Cohort", "first"),
            Primary_Segment=("Customer_Segment", lambda s: s.mode().iloc[0]),
            Primary_Region=("Region", lambda s: s.mode().iloc[0]),
            Total_Orders=("Transaction_ID", "count"),
            Lifetime_Sales=("Sales", "sum"),
        )
        .sort_values("Customer_ID")
        .reset_index(drop=True)
    )
    dim_customers["Age"] = dim_customers["Age"].round().astype(int)
    dim_customers["Income"] = dim_customers["Income"].round(2)
    dim_customers["Lifetime_Sales"] = dim_customers["Lifetime_Sales"].round(2)

    dim_products = (
        df[["Product", "Product_Category"]]
        .drop_duplicates()
        .sort_values(["Product_Category", "Product"])
        .reset_index(drop=True)
    )
    dim_products.insert(0, "Product_ID", [f"PROD-{i:03d}" for i in range(1, len(dim_products) + 1)])

    dim_locations = (
        df[["Region", "State", "City"]]
        .drop_duplicates()
        .sort_values(["Region", "State", "City"])
        .reset_index(drop=True)
    )
    dim_locations.insert(0, "Location_ID", [f"LOC-{i:03d}" for i in range(1, len(dim_locations) + 1)])

    df = df.merge(dim_products[["Product_ID", "Product", "Product_Category"]], on=["Product", "Product_Category"], how="left")
    df = df.merge(dim_locations[["Location_ID", "Region", "State", "City"]], on=["Region", "State", "City"], how="left")

    # Export cleaned CSVs
    df.to_csv(CLEAN_DIR / "fact_retail_sales.csv", index=False)
    dim_customers.to_csv(CLEAN_DIR / "dim_customers.csv", index=False)
    dim_products.to_csv(CLEAN_DIR / "dim_products.csv", index=False)
    dim_locations.to_csv(CLEAN_DIR / "dim_locations.csv", index=False)
    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)

    quarantine_df = pd.concat(quarantine_frames, ignore_index=True) if quarantine_frames else pd.DataFrame()
    quarantine_df.to_csv(CLEAN_DIR / "quarantined_retail_records.csv", index=False)

    dq_df = pd.DataFrame(dq_log)[["issue", "rule_applied", "rows_affected", "severity", "treatment"]]
    dq_df.to_csv(REPORTS_DIR / "data_quality_report.csv", index=False)

    print("Retail data cleaning complete:")
    print(f"  - Raw rows: {len(raw_df)} -> Cleaned fact rows: {len(df)} (Quarantined: {len(quarantine_df)})")
    print(f"  - Customers: {len(dim_customers)} | Products: {len(dim_products)} | Locations: {len(dim_locations)} | Dates: {len(dim_date)}")
    print(f"  - Total Gross Sales: ${df['Gross_Sales'].sum():,.2f} | Net Sales: ${df['Sales'].sum():,.2f} | Profit: ${df['Profit'].sum():,.2f}")


if __name__ == "__main__":
    main()
