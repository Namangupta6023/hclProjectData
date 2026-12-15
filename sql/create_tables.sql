-- =====================================================================
-- create_tables.sql   (Oracle Database 12c or later)
-- Project : Sales Performance Dashboard - Retail and E-commerce
-- Run in  : Oracle SQL Developer -> open this file -> "Run Script" (F5)
--
-- Design (simple star-style layout):
--   SALES_STG   staging table, receives the CSV exactly as it is
--   DIM_PRODUCT product master (product_id, name, category)
--   SALES       final fact table with primary key, foreign key and constraints
-- =====================================================================

-- ---------- 0. Drop old tables so the script can be re-run ----------
BEGIN EXECUTE IMMEDIATE 'DROP TABLE sales PURGE';       EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_product PURGE'; EXCEPTION WHEN OTHERS THEN NULL; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE sales_stg PURGE';   EXCEPTION WHEN OTHERS THEN NULL; END;
/

-- ---------- 1. Staging table (same columns, same order as data/cleaned_sales.csv) ----------
-- order_date is VARCHAR2 here on purpose: it is converted with TO_DATE later,
-- which avoids date-format problems in the import wizard.
CREATE TABLE sales_stg (
    line_id       NUMBER(10),
    order_id      VARCHAR2(20),
    order_date    VARCHAR2(10),
    order_year    NUMBER(4),
    order_month   NUMBER(2),
    month_name    VARCHAR2(3),
    year_month    VARCHAR2(7),
    product_id    VARCHAR2(10),
    product_name  VARCHAR2(100),
    category      VARCHAR2(50),
    quantity      NUMBER(5),
    unit_price    NUMBER(12,2),
    unit_cost     NUMBER(12,2),
    sales_amount  NUMBER(14,2),
    profit        NUMBER(14,2),
    region        VARCHAR2(20),
    state         VARCHAR2(40),
    customer_id   VARCHAR2(20)
);

-- ---------- 2. Product dimension ----------
CREATE TABLE dim_product (
    product_id    VARCHAR2(10)  CONSTRAINT pk_dim_product PRIMARY KEY,
    product_name  VARCHAR2(100) NOT NULL CONSTRAINT uq_product_name UNIQUE,
    category      VARCHAR2(50)  NOT NULL
);

-- ---------- 3. Sales fact table ----------
CREATE TABLE sales (
    line_id       NUMBER(10)    CONSTRAINT pk_sales PRIMARY KEY,   -- one row per order line
    order_id      VARCHAR2(20)  NOT NULL,                          -- an order can have several lines
    order_date    DATE          NOT NULL,
    product_id    VARCHAR2(10)  NOT NULL CONSTRAINT fk_sales_product REFERENCES dim_product (product_id),
    quantity      NUMBER(5)     NOT NULL CONSTRAINT ck_sales_qty    CHECK (quantity > 0),
    unit_price    NUMBER(12,2)  NOT NULL CONSTRAINT ck_sales_price  CHECK (unit_price > 0),
    unit_cost     NUMBER(12,2)  CONSTRAINT ck_sales_cost CHECK (unit_cost >= 0),
    sales_amount  NUMBER(14,2)  NOT NULL CONSTRAINT ck_sales_amount CHECK (sales_amount > 0),
    profit        NUMBER(14,2),
    region        VARCHAR2(20)  NOT NULL CONSTRAINT ck_sales_region
                  CHECK (region IN ('North','South','East','West','Central')),
    state         VARCHAR2(40)  NOT NULL,
    customer_id   VARCHAR2(20)  NOT NULL
);

CREATE INDEX idx_sales_date     ON sales (order_date);
CREATE INDEX idx_sales_region   ON sales (region);
CREATE INDEX idx_sales_customer ON sales (customer_id);
CREATE INDEX idx_sales_order    ON sales (order_id);

-- ---------- 4. Move data from staging into the final tables ----------
-- RUN THIS PART ONLY AFTER you have imported the CSV into SALES_STG
-- (see import_instructions.md).  Select the statements below and press F5.

INSERT INTO dim_product (product_id, product_name, category)
SELECT DISTINCT product_id, product_name, category
FROM   sales_stg;

INSERT INTO sales (line_id, order_id, order_date, product_id, quantity, unit_price,
                   unit_cost, sales_amount, profit, region, state, customer_id)
SELECT line_id, order_id, TO_DATE(order_date, 'YYYY-MM-DD'), product_id, quantity, unit_price,
       unit_cost, sales_amount, profit, region, state, customer_id
FROM   sales_stg;

COMMIT;

-- ---------- 5. Quick check ----------
SELECT COUNT(*) AS rows_in_stg   FROM sales_stg;   -- must equal rows in the CSV
SELECT COUNT(*) AS rows_in_sales FROM sales;       -- must equal rows_in_stg
SELECT COUNT(*) AS products      FROM dim_product; -- 30 for the sample data
