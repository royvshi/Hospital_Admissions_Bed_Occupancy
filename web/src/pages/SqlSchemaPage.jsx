import React, { useState } from 'react';
import CodeBlock from '../components/CodeBlock';
import { assetUrl } from '../utils/assets';

const QUERY_TABS = [
  { id: 'q1_kpi_summary.csv', label: 'Q1 Executive KPIs' },
  { id: 'q2_top_products.csv', label: 'Q2 Top 10 SKUs (DENSE_RANK)' },
  { id: 'q3_monthly_sales_mom.csv', label: 'Q3 MoM Growth (LAG)' },
  { id: 'q4_regional_performance.csv', label: 'Q4 Regional Share' },
  { id: 'q5_category_performance.csv', label: 'Q5 Categories & Margin' },
  { id: 'q6_segment_age_cohort.csv', label: 'Q6 Segment x Age Cohort' },
  { id: 'q7_delivery_and_returns.csv', label: 'Q7 Delivery SLA & Returns' },
];

const STAR_SCHEMA_DDL = `CREATE TABLE FACT_RETAIL_SALES (
    TRANSACTION_ID      VARCHAR2(20)   NOT NULL,
    CUSTOMER_ID         VARCHAR2(20)   NOT NULL,
    PRODUCT_ID          VARCHAR2(15)   NOT NULL,
    LOCATION_ID         VARCHAR2(15)   NOT NULL,
    DATE_KEY            NUMBER(8)      NOT NULL,
    ORDER_DATE          DATE           NOT NULL,
    DELIVERY_DATE       DATE,
    QUANTITY            NUMBER(6)      NOT NULL,
    UNIT_PRICE          NUMBER(12, 2)  NOT NULL,
    DISCOUNT            NUMBER(5, 4)   NOT NULL,
    SALES               NUMBER(14, 2)  NOT NULL,
    PROFIT              NUMBER(14, 2)  NOT NULL,
    CONSTRAINT PK_FACT_RETAIL_SALES PRIMARY KEY (TRANSACTION_ID),
    CONSTRAINT FK_FACT_CUSTOMER FOREIGN KEY (CUSTOMER_ID) REFERENCES DIM_CUSTOMERS (CUSTOMER_ID),
    CONSTRAINT FK_FACT_PRODUCT  FOREIGN KEY (PRODUCT_ID)  REFERENCES DIM_PRODUCTS (PRODUCT_ID),
    CONSTRAINT FK_FACT_LOCATION FOREIGN KEY (LOCATION_ID) REFERENCES DIM_LOCATIONS (LOCATION_ID),
    CONSTRAINT FK_FACT_DATE     FOREIGN KEY (DATE_KEY)    REFERENCES DIM_DATE (DATE_KEY),
    CONSTRAINT CHK_FACT_DELIVERY CHECK (DELIVERY_DATE IS NULL OR DELIVERY_DATE >= ORDER_DATE)
);`;

const MOM_QUERY_SQL = `WITH MONTHLY_BASE AS (
    SELECT d.YEAR_MONTH, d.MONTH_NAME,
           COUNT(f.TRANSACTION_ID) AS ORDERS,
           ROUND(SUM(f.SALES), 2)  AS NET_SALES,
           ROUND(SUM(f.PROFIT), 2) AS PROFIT
    FROM FACT_RETAIL_SALES f
    JOIN DIM_DATE d ON f.DATE_KEY = d.DATE_KEY
    GROUP BY d.YEAR_MONTH, d.MONTH_NAME
)
SELECT YEAR_MONTH, MONTH_NAME, ORDERS, NET_SALES, PROFIT,
       LAG(NET_SALES) OVER (ORDER BY YEAR_MONTH) AS PREV_MONTH_SALES,
       ROUND((NET_SALES - LAG(NET_SALES) OVER (ORDER BY YEAR_MONTH)) * 100.0
             / NULLIF(LAG(NET_SALES) OVER (ORDER BY YEAR_MONTH), 0), 2) AS MOM_GROWTH_PCT
FROM MONTHLY_BASE ORDER BY YEAR_MONTH;`;

export default function SqlSchemaPage({ sqlResults }) {
  const [activeTab, setActiveTab] = useState(QUERY_TABS[0].id);
  const activeRows = sqlResults[activeTab] || [];
  const cols = activeRows.length > 0 ? Object.keys(activeRows[0]) : [];

  return (
    <div>
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Entity-Relationship (ER) Diagram</h2>
              <p className="card-subtitle">Oracle SQL 1:N relational constraints across 4 dimensions</p>
            </div>
          </div>
          <img src={assetUrl('/assets/ER_Diagram.png')} alt="Retail ER Diagram" className="img-frame" />
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">Dimensional Star Schema (BI Model)</h2>
              <p className="card-subtitle">FACT_RETAIL_SALES surrounded by Customer, Product, Location & Date</p>
            </div>
          </div>
          <img src={assetUrl('/assets/Star_Schema.png')} alt="Retail Star Schema" className="img-frame" />
        </div>
      </div>

      <div className="grid-2">
        <CodeBlock title="sql/schema.sql — Oracle Star Schema DDL" language="sql" code={STAR_SCHEMA_DDL} />
        <CodeBlock title="sql/queries.sql — Window Function MoM Growth (LAG)" language="sql" code={MOM_QUERY_SQL} />
      </div>

      <div className="card" style={{ marginTop: '1.15rem' }}>
        <div className="card-header">
          <div>
            <h2 className="card-title">Verified Oracle / SQLite Query Output Explorer</h2>
            <p className="card-subtitle">Live outputs from reports/sql_results/*.csv executed directly on the loaded warehouse</p>
          </div>
        </div>

        <div className="tabs-row">
          {QUERY_TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              className={`tab-btn ${activeTab === t.id ? 'active' : ''}`}
              onClick={() => setActiveTab(t.id)}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                {cols.map((col) => (
                  <th key={col}>{col}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {activeRows.map((row, idx) => (
                <tr key={idx}>
                  {cols.map((col) => (
                    <td key={col}>{row[col]}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
