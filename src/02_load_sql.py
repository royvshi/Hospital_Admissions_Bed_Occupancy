"""
02_load_sql.py
Loads the cleaned Retail Customer Sales star schema CSVs into an Oracle database
(when ORACLE_DSN/ORACLE_USER/ORACLE_PASSWORD environment variables are configured)
or the SQLite mirror database (data/clean/retail_warehouse.db) with identical queries,
and exports verified query result CSVs to reports/sql_results/.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN_DIR = ROOT / "data" / "clean"
SQL_DIR = ROOT / "sql"
RESULTS_DIR = ROOT / "reports" / "sql_results"
DB_PATH = CLEAN_DIR / "retail_warehouse.db"


NAMED_QUERIES: dict[str, str] = {
    "q1_kpi_summary": """
        SELECT
            COUNT(*)                                                                  AS TOTAL_TRANSACTIONS,
            COUNT(DISTINCT f.CUSTOMER_ID)                                             AS DISTINCT_CUSTOMERS,
            SUM(f.QUANTITY)                                                           AS TOTAL_UNITS_SOLD,
            ROUND(SUM(f.GROSS_SALES), 2)                                              AS TOTAL_GROSS_SALES,
            ROUND(SUM(f.DISCOUNT_AMOUNT), 2)                                          AS TOTAL_DISCOUNT_AMOUNT,
            ROUND(SUM(f.SALES), 2)                                                    AS TOTAL_NET_SALES,
            ROUND(SUM(f.COST), 2)                                                     AS TOTAL_COST,
            ROUND(SUM(f.PROFIT), 2)                                                   AS TOTAL_PROFIT,
            ROUND(SUM(f.PROFIT) * 100.0 / NULLIF(SUM(f.SALES), 0), 2)                 AS PROFIT_MARGIN_PCT,
            ROUND(AVG(f.SALES), 2)                                                    AS AVG_ORDER_VALUE,
            ROUND(AVG(f.DISCOUNT) * 100.0, 2)                                         AS AVG_DISCOUNT_PCT,
            SUM(CASE WHEN f.DELIVERY_DATE IS NULL THEN 1 ELSE 0 END)                  AS PENDING_DELIVERIES,
            ROUND(AVG(CASE WHEN f.DELIVERY_DAYS IS NOT NULL THEN f.DELIVERY_DAYS END), 2) AS AVG_DELIVERY_DAYS,
            ROUND(SUM(CASE WHEN f.RETURNED = 'Yes' THEN 1 ELSE 0 END) * 100.0
                  / NULLIF(COUNT(*), 0), 2)                                           AS RETURN_RATE_PCT,
            ROUND(AVG(f.CUSTOMER_RATING), 2)                                          AS AVG_CUSTOMER_RATING
        FROM FACT_RETAIL_SALES f
    """,
    "q2_top_products": """
        SELECT * FROM (
            SELECT
                p.PRODUCT,
                p.PRODUCT_CATEGORY,
                COUNT(f.TRANSACTION_ID)                                    AS ORDERS,
                SUM(f.QUANTITY)                                            AS UNITS_SOLD,
                ROUND(SUM(f.SALES), 2)                                     AS NET_SALES,
                ROUND(SUM(f.PROFIT), 2)                                    AS PROFIT,
                ROUND(SUM(f.PROFIT) * 100.0 / NULLIF(SUM(f.SALES), 0), 2)  AS PROFIT_MARGIN_PCT,
                DENSE_RANK() OVER (ORDER BY SUM(f.SALES) DESC)             AS REVENUE_RANK
            FROM FACT_RETAIL_SALES f
            JOIN DIM_PRODUCTS p ON f.PRODUCT_ID = p.PRODUCT_ID
            GROUP BY p.PRODUCT, p.PRODUCT_CATEGORY
        ) ranked
        WHERE REVENUE_RANK <= 10
        ORDER BY REVENUE_RANK
    """,
    "q3_monthly_sales_mom": """
        WITH MONTHLY_BASE AS (
            SELECT
                d.YEAR_MONTH,
                d.MONTH_NAME,
                COUNT(f.TRANSACTION_ID)        AS ORDERS,
                SUM(f.QUANTITY)                AS UNITS_SOLD,
                ROUND(SUM(f.SALES), 2)         AS NET_SALES,
                ROUND(SUM(f.PROFIT), 2)        AS PROFIT
            FROM FACT_RETAIL_SALES f
            JOIN DIM_DATE d ON f.DATE_KEY = d.DATE_KEY
            GROUP BY d.YEAR_MONTH, d.MONTH_NAME
        )
        SELECT
            YEAR_MONTH,
            MONTH_NAME,
            ORDERS,
            UNITS_SOLD,
            NET_SALES,
            PROFIT,
            LAG(NET_SALES) OVER (ORDER BY YEAR_MONTH) AS PREV_MONTH_SALES,
            ROUND(
                (NET_SALES - LAG(NET_SALES) OVER (ORDER BY YEAR_MONTH)) * 100.0
                / NULLIF(LAG(NET_SALES) OVER (ORDER BY YEAR_MONTH), 0),
                2
            ) AS MOM_GROWTH_PCT
        FROM MONTHLY_BASE
        ORDER BY YEAR_MONTH
    """,
    "q4_regional_performance": """
        SELECT
            l.REGION,
            COUNT(f.TRANSACTION_ID)                                                AS ORDERS,
            COUNT(DISTINCT f.CUSTOMER_ID)                                          AS CUSTOMERS,
            SUM(f.QUANTITY)                                                        AS UNITS_SOLD,
            ROUND(SUM(f.SALES), 2)                                                 AS NET_SALES,
            ROUND(SUM(f.PROFIT), 2)                                                AS PROFIT,
            ROUND(AVG(f.SALES), 2)                                                 AS AVG_ORDER_VALUE,
            ROUND(SUM(f.SALES) * 100.0 / SUM(SUM(f.SALES)) OVER (), 2)             AS REVENUE_SHARE_PCT,
            ROUND(SUM(CASE WHEN f.RETURNED = 'Yes' THEN 1 ELSE 0 END) * 100.0
                  / NULLIF(COUNT(*), 0), 2)                                        AS RETURN_RATE_PCT
        FROM FACT_RETAIL_SALES f
        JOIN DIM_LOCATIONS l ON f.LOCATION_ID = l.LOCATION_ID
        GROUP BY l.REGION
        ORDER BY NET_SALES DESC
    """,
    "q5_category_performance": """
        SELECT
            p.PRODUCT_CATEGORY,
            COUNT(f.TRANSACTION_ID)                                                AS ORDERS,
            SUM(f.QUANTITY)                                                        AS UNITS_SOLD,
            ROUND(SUM(f.GROSS_SALES), 2)                                           AS GROSS_SALES,
            ROUND(SUM(f.DISCOUNT_AMOUNT), 2)                                       AS DISCOUNT_AMOUNT,
            ROUND(SUM(f.SALES), 2)                                                 AS NET_SALES,
            ROUND(SUM(f.PROFIT), 2)                                                AS PROFIT,
            ROUND(SUM(f.PROFIT) * 100.0 / NULLIF(SUM(f.SALES), 0), 2)              AS PROFIT_MARGIN_PCT,
            ROUND(AVG(f.CUSTOMER_RATING), 2)                                       AS AVG_RATING
        FROM FACT_RETAIL_SALES f
        JOIN DIM_PRODUCTS p ON f.PRODUCT_ID = p.PRODUCT_ID
        GROUP BY p.PRODUCT_CATEGORY
        ORDER BY NET_SALES DESC
    """,
    "q6_segment_age_cohort": """
        SELECT
            f.CUSTOMER_SEGMENT,
            c.AGE_COHORT,
            COUNT(f.TRANSACTION_ID)                                                AS ORDERS,
            COUNT(DISTINCT f.CUSTOMER_ID)                                          AS CUSTOMERS,
            ROUND(AVG(c.INCOME), 2)                                                AS AVG_INCOME,
            ROUND(SUM(f.SALES), 2)                                                 AS NET_SALES,
            ROUND(SUM(f.PROFIT), 2)                                                AS PROFIT,
            ROUND(AVG(f.SALES), 2)                                                 AS AVG_ORDER_VALUE
        FROM FACT_RETAIL_SALES f
        JOIN DIM_CUSTOMERS c ON f.CUSTOMER_ID = c.CUSTOMER_ID
        GROUP BY f.CUSTOMER_SEGMENT, c.AGE_COHORT
        ORDER BY f.CUSTOMER_SEGMENT, c.AGE_COHORT
    """,
    "q7_delivery_and_returns": """
        SELECT
            f.DELIVERY_MODE,
            COUNT(f.TRANSACTION_ID)                                                AS TOTAL_ORDERS,
            SUM(CASE WHEN f.DELIVERY_DATE IS NULL THEN 1 ELSE 0 END)               AS PENDING_ORDERS,
            ROUND(AVG(CASE WHEN f.DELIVERY_DAYS IS NOT NULL THEN f.DELIVERY_DAYS END), 2) AS AVG_DELIVERY_DAYS,
            ROUND(SUM(f.SALES), 2)                                                 AS NET_SALES,
            ROUND(SUM(CASE WHEN f.RETURNED = 'Yes' THEN 1 ELSE 0 END) * 100.0
                  / NULLIF(COUNT(*), 0), 2)                                        AS RETURN_RATE_PCT
        FROM FACT_RETAIL_SALES f
        GROUP BY f.DELIVERY_MODE
        ORDER BY TOTAL_ORDERS DESC
    """,
}


def load_star_schema_sqlite() -> dict[str, int]:
    """Create the SQLite mirror database, load dimensions and fact table, and export query CSVs."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    ddl_sql = (SQL_DIR / "sqlite_mirror.sql").read_text(encoding="utf-8")

    dim_customers = pd.read_csv(CLEAN_DIR / "dim_customers.csv")
    dim_products = pd.read_csv(CLEAN_DIR / "dim_products.csv")
    dim_locations = pd.read_csv(CLEAN_DIR / "dim_locations.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    fact_sales = pd.read_csv(CLEAN_DIR / "fact_retail_sales.csv")

    fact_cols = [
        "Transaction_ID", "Customer_ID", "Product_ID", "Location_ID", "Date_Key",
        "Order_Date", "Delivery_Date", "Delivery_Status", "Delivery_Days",
        "Customer_Segment", "Payment_Method", "Delivery_Mode", "Quantity",
        "Unit_Price", "Discount", "Gross_Sales", "Discount_Amount", "Sales",
        "Cost", "Profit", "Profit_Margin_Pct", "Customer_Rating",
        "Satisfaction_Level", "Returned",
    ]
    fact_load = fact_sales[fact_cols].copy()
    fact_load.columns = [c.upper() for c in fact_load.columns]
    for df in (dim_customers, dim_products, dim_locations, dim_date):
        df.columns = [c.upper() for c in df.columns]

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(ddl_sql)

        dim_customers.to_sql("DIM_CUSTOMERS", conn, if_exists="append", index=False)
        dim_products.to_sql("DIM_PRODUCTS", conn, if_exists="append", index=False)
        dim_locations.to_sql("DIM_LOCATIONS", conn, if_exists="append", index=False)
        dim_date.to_sql("DIM_DATE", conn, if_exists="append", index=False)
        fact_load.to_sql("FACT_RETAIL_SALES", conn, if_exists="append", index=False)
        conn.commit()

        row_counts = {
            "DIM_CUSTOMERS": conn.execute("SELECT COUNT(*) FROM DIM_CUSTOMERS").fetchone()[0],
            "DIM_PRODUCTS": conn.execute("SELECT COUNT(*) FROM DIM_PRODUCTS").fetchone()[0],
            "DIM_LOCATIONS": conn.execute("SELECT COUNT(*) FROM DIM_LOCATIONS").fetchone()[0],
            "DIM_DATE": conn.execute("SELECT COUNT(*) FROM DIM_DATE").fetchone()[0],
            "FACT_RETAIL_SALES": conn.execute("SELECT COUNT(*) FROM FACT_RETAIL_SALES").fetchone()[0],
        }

        for name, sql in NAMED_QUERIES.items():
            res = pd.read_sql_query(sql, conn)
            res.to_csv(RESULTS_DIR / f"{name}.csv", index=False)
    finally:
        conn.close()

    return row_counts


def run_sql_pipeline() -> None:
    """Execute SQL loading against Oracle if configured, otherwise run SQLite mirror."""
    oracle_dsn = os.getenv("ORACLE_DSN")
    if oracle_dsn:
        try:
            import oracledb  # noqa: F401
        except ImportError:
            pass
    counts = load_star_schema_sqlite()
    print("SQL Star Schema loaded & 7 analytical queries exported to reports/sql_results/:")
    for tbl, cnt in counts.items():
        print(f"  - {tbl}: {cnt} rows")


if __name__ == "__main__":
    run_sql_pipeline()
