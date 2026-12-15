-- ============================================================================
-- create_tables.sql  (Oracle Database 12c+)
-- Star-schema DDL and staging load for the Retail Customer Sales dataset.
--
-- Architecture:
--   RETAIL_SALES_STG  Raw landing table matching data/retail_customer_sales_cleaned.csv
--   DIM_PRODUCT       Product catalog dimension (25 SKUs across 5 categories)
--   DIM_CUSTOMER      Customer demographic dimension (1,576 unique customers)
--   RETAIL_SALES      Transaction fact table with FK and domain constraints
-- ============================================================================

-- 0. Idempotent cleanup
BEGIN EXECUTE IMMEDIATE 'DROP TABLE retail_sales PURGE';     EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_customer PURGE';     EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_product PURGE';      EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE retail_sales_stg PURGE'; EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- 1. Staging table (37 columns aligned with data/retail_customer_sales_cleaned.csv)
CREATE TABLE retail_sales_stg (
    transaction_id     VARCHAR2(20),
    order_date         VARCHAR2(10),
    delivery_date      VARCHAR2(10),
    delivery_days      NUMBER(4),
    order_year         NUMBER(4),
    order_quarter      VARCHAR2(2),
    order_month        NUMBER(2),
    month_name         VARCHAR2(3),
    year_month         VARCHAR2(7),
    customer_id        VARCHAR2(20),
    age                NUMBER(3),
    age_group          VARCHAR2(10),
    gender             VARCHAR2(10),
    income             NUMBER(12,2),
    income_bracket     VARCHAR2(15),
    customer_segment   VARCHAR2(20),
    region             VARCHAR2(15),
    state              VARCHAR2(40),
    city               VARCHAR2(50),
    product_id         VARCHAR2(10),
    product_name       VARCHAR2(100),
    product_category   VARCHAR2(50),
    quantity           NUMBER(5),
    unit_price         NUMBER(12,2),
    gross_amount       NUMBER(14,2),
    discount_rate      NUMBER(5,2),
    discount_amount    NUMBER(14,2),
    sales_amount       NUMBER(14,2),
    cost_amount        NUMBER(14,2),
    profit_amount      NUMBER(14,2),
    profit_margin_pct  NUMBER(6,2),
    payment_method     VARCHAR2(30),
    delivery_mode      VARCHAR2(20),
    customer_rating    NUMBER(2),
    satisfaction_level VARCHAR2(20),
    returned           VARCHAR2(5),
    is_returned        NUMBER(1)
);

-- 2. Product Dimension
CREATE TABLE dim_product (
    product_id        VARCHAR2(10)  CONSTRAINT pk_dim_product PRIMARY KEY,
    product_name      VARCHAR2(100) NOT NULL CONSTRAINT uq_dim_prod_name UNIQUE,
    product_category  VARCHAR2(50)  NOT NULL
);

-- 3. Customer Dimension
CREATE TABLE dim_customer (
    customer_id     VARCHAR2(20)  CONSTRAINT pk_dim_customer PRIMARY KEY,
    age             NUMBER(3)     NOT NULL CONSTRAINT ck_cust_age CHECK (age BETWEEN 18 AND 100),
    age_group       VARCHAR2(10)  NOT NULL,
    gender          VARCHAR2(10)  NOT NULL CONSTRAINT ck_cust_gender CHECK (gender IN ('Male', 'Female')),
    income          NUMBER(12,2)  NOT NULL CONSTRAINT ck_cust_income CHECK (income > 0),
    income_bracket  VARCHAR2(15)  NOT NULL
);

-- 4. Fact Table
CREATE TABLE retail_sales (
    transaction_id     VARCHAR2(20)  CONSTRAINT pk_retail_sales PRIMARY KEY,
    order_date         DATE          NOT NULL,
    delivery_date      DATE,
    delivery_days      NUMBER(4)     CONSTRAINT ck_rs_deliv_days CHECK (delivery_days >= 0),
    customer_id        VARCHAR2(20)  NOT NULL CONSTRAINT fk_rs_customer REFERENCES dim_customer (customer_id),
    product_id         VARCHAR2(10)  NOT NULL CONSTRAINT fk_rs_product  REFERENCES dim_product (product_id),
    customer_segment   VARCHAR2(20)  NOT NULL,
    region             VARCHAR2(15)  NOT NULL CONSTRAINT ck_rs_region   CHECK (region IN ('North', 'South', 'East', 'West')),
    state              VARCHAR2(40)  NOT NULL,
    city               VARCHAR2(50)  NOT NULL,
    quantity           NUMBER(5)     NOT NULL CONSTRAINT ck_rs_qty      CHECK (quantity > 0),
    unit_price         NUMBER(12,2)  NOT NULL CONSTRAINT ck_rs_price    CHECK (unit_price > 0),
    gross_amount       NUMBER(14,2)  NOT NULL,
    discount_rate      NUMBER(5,2)   NOT NULL CONSTRAINT ck_rs_disc     CHECK (discount_rate BETWEEN 0 AND 1),
    discount_amount    NUMBER(14,2)  NOT NULL,
    sales_amount       NUMBER(14,2)  NOT NULL CONSTRAINT ck_rs_sales    CHECK (sales_amount > 0),
    cost_amount        NUMBER(14,2)  NOT NULL CONSTRAINT ck_rs_cost     CHECK (cost_amount >= 0),
    profit_amount      NUMBER(14,2)  NOT NULL,
    profit_margin_pct  NUMBER(6,2)   NOT NULL,
    payment_method     VARCHAR2(30)  NOT NULL,
    delivery_mode      VARCHAR2(20)  NOT NULL,
    customer_rating    NUMBER(2),
    satisfaction_level VARCHAR2(20)  NOT NULL,
    returned           VARCHAR2(5)   NOT NULL CONSTRAINT ck_rs_ret      CHECK (returned IN ('Yes', 'No')),
    is_returned        NUMBER(1)     NOT NULL CONSTRAINT ck_rs_is_ret   CHECK (is_returned IN (0, 1))
);

CREATE INDEX idx_rs_order_date ON retail_sales (order_date);
CREATE INDEX idx_rs_region     ON retail_sales (region);
CREATE INDEX idx_rs_customer   ON retail_sales (customer_id);
CREATE INDEX idx_rs_product    ON retail_sales (product_id);
CREATE INDEX idx_rs_segment    ON retail_sales (customer_segment);

-- ============================================================================
-- 5. Populate Star Schema from Staging (execute AFTER CSV import into STG)
-- ============================================================================
INSERT INTO dim_product (product_id, product_name, product_category)
SELECT DISTINCT product_id, product_name, product_category
FROM   retail_sales_stg;

INSERT INTO dim_customer (customer_id, age, age_group, gender, income, income_bracket)
SELECT DISTINCT customer_id, age, age_group, gender, income, income_bracket
FROM   retail_sales_stg;

INSERT INTO retail_sales (
    transaction_id, order_date, delivery_date, delivery_days,
    customer_id, product_id, customer_segment, region, state, city,
    quantity, unit_price, gross_amount, discount_rate, discount_amount,
    sales_amount, cost_amount, profit_amount, profit_margin_pct,
    payment_method, delivery_mode, customer_rating, satisfaction_level,
    returned, is_returned
)
SELECT
    transaction_id,
    TO_DATE(order_date, 'YYYY-MM-DD'),
    CASE WHEN delivery_date IS NOT NULL THEN TO_DATE(delivery_date, 'YYYY-MM-DD') END,
    delivery_days,
    customer_id, product_id, customer_segment, region, state, city,
    quantity, unit_price, gross_amount, discount_rate, discount_amount,
    sales_amount, cost_amount, profit_amount, profit_margin_pct,
    payment_method, delivery_mode, customer_rating, satisfaction_level,
    returned, is_returned
FROM retail_sales_stg;

COMMIT;

-- 6. Post-load row verification
SELECT COUNT(*) AS stg_rows      FROM retail_sales_stg;  -- Expect 7,000
SELECT COUNT(*) AS fact_rows     FROM retail_sales;      -- Expect 7,000
SELECT COUNT(*) AS product_count FROM dim_product;       -- Expect 25
SELECT COUNT(*) AS cust_count    FROM dim_customer;      -- Expect 1,576
