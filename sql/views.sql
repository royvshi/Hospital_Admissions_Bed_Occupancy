-- ============================================================================
-- RETAIL CUSTOMER SALES DASHBOARD — ORACLE SQL ANALYTICAL VIEWS
-- ============================================================================

CREATE OR REPLACE VIEW VW_SALES_FACT_CONFORMED AS
SELECT
    f.TRANSACTION_ID,
    f.ORDER_DATE,
    f.DELIVERY_DATE,
    f.DELIVERY_STATUS,
    f.DELIVERY_DAYS,
    d.YEAR,
    d.QUARTER,
    d.YEAR_MONTH,
    d.MONTH_NAME,
    c.CUSTOMER_ID,
    c.AGE,
    c.AGE_COHORT,
    c.GENDER,
    c.INCOME,
    f.CUSTOMER_SEGMENT,
    l.REGION,
    l.STATE,
    l.CITY,
    p.PRODUCT_ID,
    p.PRODUCT_CATEGORY,
    p.PRODUCT,
    f.QUANTITY,
    f.UNIT_PRICE,
    f.DISCOUNT,
    f.GROSS_SALES,
    f.DISCOUNT_AMOUNT,
    f.SALES,
    f.COST,
    f.PROFIT,
    f.PROFIT_MARGIN_PCT,
    f.PAYMENT_METHOD,
    f.DELIVERY_MODE,
    f.CUSTOMER_RATING,
    f.SATISFACTION_LEVEL,
    f.RETURNED
FROM FACT_RETAIL_SALES f
JOIN DIM_CUSTOMERS c ON f.CUSTOMER_ID = c.CUSTOMER_ID
JOIN DIM_PRODUCTS p  ON f.PRODUCT_ID  = p.PRODUCT_ID
JOIN DIM_LOCATIONS l ON f.LOCATION_ID = l.LOCATION_ID
JOIN DIM_DATE d      ON f.DATE_KEY    = d.DATE_KEY;

CREATE OR REPLACE VIEW VW_MONTHLY_SALES_TREND AS
SELECT
    d.YEAR_MONTH,
    d.YEAR,
    d.MONTH_NUM,
    d.MONTH_NAME,
    COUNT(f.TRANSACTION_ID)                                    AS ORDERS,
    SUM(f.QUANTITY)                                            AS UNITS_SOLD,
    ROUND(SUM(f.GROSS_SALES), 2)                               AS GROSS_SALES,
    ROUND(SUM(f.SALES), 2)                                     AS NET_SALES,
    ROUND(SUM(f.PROFIT), 2)                                    AS PROFIT,
    ROUND(SUM(f.PROFIT) * 100.0 / NULLIF(SUM(f.SALES), 0), 2)  AS PROFIT_MARGIN_PCT
FROM FACT_RETAIL_SALES f
JOIN DIM_DATE d ON f.DATE_KEY = d.DATE_KEY
GROUP BY d.YEAR_MONTH, d.YEAR, d.MONTH_NUM, d.MONTH_NAME
ORDER BY d.YEAR_MONTH;

CREATE OR REPLACE VIEW VW_PRODUCT_PERFORMANCE_RANKING AS
SELECT
    p.PRODUCT_ID,
    p.PRODUCT,
    p.PRODUCT_CATEGORY,
    COUNT(f.TRANSACTION_ID)                                    AS ORDERS,
    SUM(f.QUANTITY)                                            AS UNITS_SOLD,
    ROUND(SUM(f.SALES), 2)                                     AS NET_SALES,
    ROUND(SUM(f.PROFIT), 2)                                    AS PROFIT,
    ROUND(AVG(f.DISCOUNT) * 100.0, 2)                          AS AVG_DISCOUNT_PCT,
    DENSE_RANK() OVER (ORDER BY SUM(f.SALES) DESC)             AS REVENUE_RANK
FROM FACT_RETAIL_SALES f
JOIN DIM_PRODUCTS p ON f.PRODUCT_ID = p.PRODUCT_ID
GROUP BY p.PRODUCT_ID, p.PRODUCT, p.PRODUCT_CATEGORY;

CREATE OR REPLACE VIEW VW_REGIONAL_STORE_METRICS AS
SELECT
    l.REGION,
    COUNT(f.TRANSACTION_ID)                                                AS ORDERS,
    COUNT(DISTINCT f.CUSTOMER_ID)                                          AS ACTIVE_CUSTOMERS,
    ROUND(SUM(f.SALES), 2)                                                 AS NET_SALES,
    ROUND(SUM(f.PROFIT), 2)                                                AS PROFIT,
    ROUND(AVG(f.SALES), 2)                                                 AS AVG_ORDER_VALUE,
    ROUND(SUM(CASE WHEN f.RETURNED = 'Yes' THEN 1 ELSE 0 END) * 100.0
          / NULLIF(COUNT(f.TRANSACTION_ID), 0), 2)                         AS RETURN_RATE_PCT
FROM FACT_RETAIL_SALES f
JOIN DIM_LOCATIONS l ON f.LOCATION_ID = l.LOCATION_ID
GROUP BY l.REGION;
