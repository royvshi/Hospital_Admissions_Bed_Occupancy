-- ============================================================================
-- schema.sql
-- Stage P7: Oracle SQL Star-Schema DDL for Hospital Admissions & Bed Occupancy
-- Target RDBMS: Oracle Database 19c / 21c / 23ai Free
-- ============================================================================

-- Safe drop of existing tables and views (ignores ORA-00942 if not yet created)
BEGIN
    FOR v IN (SELECT view_name FROM user_views WHERE view_name IN (
        'VW_ADMISSIONS_ENRICHED',
        'VW_DEPARTMENT_KPI_SUMMARY',
        'VW_DAILY_BED_OCCUPANCY',
        'VW_MONTHLY_KPI_TRENDS'
    )) LOOP
        EXECUTE IMMEDIATE 'DROP VIEW ' || v.view_name;
    END LOOP;

    FOR t IN (SELECT table_name FROM user_tables WHERE table_name IN (
        'FACT_ADMISSIONS',
        'DIM_BEDS',
        'DIM_PATIENTS',
        'DIM_DEPARTMENTS',
        'DIM_DATE'
    )) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS';
    END LOOP;
END;
/

-- ----------------------------------------------------------------------------
-- 1. Dimension: DIM_DEPARTMENTS
-- ----------------------------------------------------------------------------
CREATE TABLE dim_departments (
    department_id    VARCHAR2(10)  NOT NULL,
    department_name  VARCHAR2(60)  NOT NULL,
    department_code  VARCHAR2(10)  NOT NULL,
    floor_wing       VARCHAR2(50)  NOT NULL,
    CONSTRAINT pk_dim_departments PRIMARY KEY (department_id),
    CONSTRAINT uq_dept_name UNIQUE (department_name),
    CONSTRAINT uq_dept_code UNIQUE (department_code)
);

-- ----------------------------------------------------------------------------
-- 2. Dimension: DIM_BEDS
-- ----------------------------------------------------------------------------
CREATE TABLE dim_beds (
    bed_id         VARCHAR2(20) NOT NULL,
    department_id  VARCHAR2(10) NOT NULL,
    bed_type       VARCHAR2(30) NOT NULL,
    ward_name      VARCHAR2(60) NOT NULL,
    bed_status     VARCHAR2(20) NOT NULL,
    CONSTRAINT pk_dim_beds PRIMARY KEY (bed_id),
    CONSTRAINT fk_beds_dept FOREIGN KEY (department_id)
        REFERENCES dim_departments (department_id),
    CONSTRAINT chk_bed_status CHECK (bed_status IN ('Active', 'Maintenance'))
);

-- ----------------------------------------------------------------------------
-- 3. Dimension: DIM_PATIENTS
-- ----------------------------------------------------------------------------
CREATE TABLE dim_patients (
    patient_id        VARCHAR2(20) NOT NULL,
    age               NUMBER(3)    NOT NULL,
    gender            VARCHAR2(15) NOT NULL,
    blood_group       VARCHAR2(10) NOT NULL,
    patient_category  VARCHAR2(20) NOT NULL,
    city              VARCHAR2(50) NOT NULL,
    CONSTRAINT pk_dim_patients PRIMARY KEY (patient_id),
    CONSTRAINT chk_patient_age CHECK (age BETWEEN 0 AND 120),
    CONSTRAINT chk_patient_gender CHECK (gender IN ('Male', 'Female', 'Other', 'Unknown')),
    CONSTRAINT chk_patient_category CHECK (patient_category IN ('Pediatric', 'Adult', 'Senior'))
);

-- ----------------------------------------------------------------------------
-- 4. Dimension: DIM_DATE (Calendar Dimension for 2025)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key         NUMBER(8)    NOT NULL,
    full_date        DATE         NOT NULL,
    year             NUMBER(4)    NOT NULL,
    quarter          VARCHAR2(2)  NOT NULL,
    month_num        NUMBER(2)    NOT NULL,
    month_name       VARCHAR2(15) NOT NULL,
    month_short      VARCHAR2(3)  NOT NULL,
    year_month       VARCHAR2(7)  NOT NULL,
    day_of_month     NUMBER(2)    NOT NULL,
    day_of_week_num  NUMBER(1)    NOT NULL,
    day_name         VARCHAR2(15) NOT NULL,
    is_weekend       NUMBER(1)    NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date_full UNIQUE (full_date),
    CONSTRAINT chk_dim_date_month CHECK (month_num BETWEEN 1 AND 12),
    CONSTRAINT chk_dim_date_weekend CHECK (is_weekend IN (0, 1))
);

-- ----------------------------------------------------------------------------
-- 5. Fact Table: FACT_ADMISSIONS
-- ----------------------------------------------------------------------------
CREATE TABLE fact_admissions (
    admission_id           VARCHAR2(20)  NOT NULL,
    patient_id             VARCHAR2(20)  NOT NULL,
    department_id          VARCHAR2(10)  NOT NULL,
    bed_id                 VARCHAR2(20)  NOT NULL,
    admit_date_key         NUMBER(8)     NOT NULL,
    discharge_date_key     NUMBER(8)     NULL,
    admission_date         DATE          NOT NULL,
    discharge_date         DATE          NULL,
    occ_end_date           DATE          NOT NULL,
    admission_type         VARCHAR2(20)  NOT NULL,
    admission_status       VARCHAR2(20)  NOT NULL,
    is_same_day_discharge  NUMBER(1)     NOT NULL,
    los_days               NUMBER(5)     NULL,
    bed_days               NUMBER(5)     NOT NULL,
    primary_diagnosis      VARCHAR2(150) NOT NULL,
    discharge_outcome      VARCHAR2(50)  NOT NULL,
    CONSTRAINT pk_fact_admissions PRIMARY KEY (admission_id),
    CONSTRAINT fk_adm_patient FOREIGN KEY (patient_id)
        REFERENCES dim_patients (patient_id),
    CONSTRAINT fk_adm_dept FOREIGN KEY (department_id)
        REFERENCES dim_departments (department_id),
    CONSTRAINT fk_adm_bed FOREIGN KEY (bed_id)
        REFERENCES dim_beds (bed_id),
    CONSTRAINT fk_adm_admit_date FOREIGN KEY (admit_date_key)
        REFERENCES dim_date (date_key),
    CONSTRAINT fk_adm_disch_date FOREIGN KEY (discharge_date_key)
        REFERENCES dim_date (date_key),
    CONSTRAINT chk_adm_type CHECK (admission_type IN ('Emergency', 'Elective', 'Urgent', 'Referral', 'Unknown')),
    CONSTRAINT chk_adm_status CHECK (admission_status IN ('Admitted', 'Discharged')),
    CONSTRAINT chk_same_day_flag CHECK (is_same_day_discharge IN (0, 1)),
    CONSTRAINT chk_los_days CHECK (los_days IS NULL OR los_days >= 1),
    CONSTRAINT chk_bed_days CHECK (bed_days >= 1),
    CONSTRAINT chk_adm_date_order CHECK (discharge_date IS NULL OR discharge_date >= admission_date),
    CONSTRAINT chk_occ_end_order CHECK (occ_end_date >= admission_date)
);

-- Indexes to accelerate analytical joins and date-range occupancy queries
CREATE INDEX idx_fact_adm_dept ON fact_admissions (department_id);
CREATE INDEX idx_fact_adm_bed ON fact_admissions (bed_id);
CREATE INDEX idx_fact_adm_patient ON fact_admissions (patient_id);
CREATE INDEX idx_fact_adm_dates ON fact_admissions (admission_date, occ_end_date);
CREATE INDEX idx_fact_adm_status ON fact_admissions (admission_status);
