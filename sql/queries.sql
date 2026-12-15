-- ============================================================================
-- RETAIL CUSTOMER SALES DASHBOARD — 7 ORACLE SQL ANALYTICAL QUERIES
-- Demonstrates: Multi-table JOIN, GROUP BY, CASE, Date Math, DENSE_RANK, LAG
-- ============================================================================

-- Q1: Executive KPI Summary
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
FROM FACT_RETAIL_SALES f;

-- Q2: Top 10 Revenue-Generating Products (Window Function DENSE_RANK)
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
ORDER BY REVENUE_RANK;

-- Q3: Monthly Sales Trend & Month-over-Month Growth % (Window Function LAG)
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
ORDER BY YEAR_MONTH;

-- Q4: Regional Sales, Profit, Share %, and Return Rate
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
ORDER BY NET_SALES DESC;

-- Q5: Product Category Performance & Profitability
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
ORDER BY NET_SALES DESC;

-- Q6: Customer Segment x Age Cohort Demographics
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
ORDER BY f.CUSTOMER_SEGMENT, c.AGE_COHORT;

-- Q7: Delivery Mode SLA, Pending Orders & Return Analysis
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
ORDER BY TOTAL_ORDERS DESC;
