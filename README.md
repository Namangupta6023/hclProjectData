# Retail Customer Sales & Performance Analytics

End-to-end business intelligence and data engineering workflow built on a multi-dimensional Indian retail transaction dataset (`2023–2024`): **Python (Pandas/Seaborn) ETL & EDA -> Oracle 12c+ Star Schema & Window-Function Analytics -> Power BI Dashboard Specification**, backed by an automated 28-point validation suite.

---

## Executive Snapshot (`7,000` Deduplicated Transactions)

| KPI | Value |
|---|---|
| **Net Revenue** | INR 76,731,189.27 |
| **Total Profit** | INR 25,127,882.66 (`32.75%` margin) |
| **Transactions** | 7,000 |
| **Units Sold** | 21,068 |
| **Average Order Value (AOV)** | INR 10,961.60 |
| **Unique Customers** | 1,576 |
| **Return Rate** | 12.57% (`880` returned orders) |
| **Avg Delivery Lead Time** | 5.65 days |
| **Avg Customer Rating** | 3.09 / 5.00 |

- **Top Region:** `East` (`INR 20.02M`, `26.1%` share), closely followed by `West` (`INR 19.76M`).
- **Leading Categories:** `Electronics` (`49.1%`) and `Furniture` (`34.0%`) contribute `83.0%` of net revenue.
- **Top Product:** `LED Monitor` (`INR 7,859,851.28`).
- **Primary Segment:** `Consumer` (`54.4%` of revenue), ahead of `Corporate` (`30.7%`) and `Home Office` (`14.9%`).

---

## Visual Overview

| Monthly Trajectory | Regional Revenue vs Profit |
|---|---|
| ![Monthly Revenue & Profit](reports/charts/01_monthly_revenue_profit_trend.png) | ![Regional Revenue & Margin](reports/charts/02_regional_revenue_margin.png) |

| Top 10 Products | Category Share |
|---|---|
| ![Top 10 Products](reports/charts/03_top10_products_revenue.png) | ![Category Share](reports/charts/04_category_revenue_share.png) |

| Orders vs Revenue | Segment & Payment Mix |
|---|---|
| ![Orders vs Revenue](reports/charts/05_orders_vs_revenue_monthly.png) | ![Segment & Payment Mix](reports/charts/06_segment_and_payment_mix.png) |

| Region x Category Matrix | Returns & Satisfaction |
|---|---|
| ![Region Category Heatmap](reports/charts/07_region_category_heatmap.png) | ![Returns & Satisfaction](reports/charts/08_returns_and_satisfaction.png) |

---

## Architecture & Pipeline

```text
data/retail_customer_sales_raw.csv (7,084 rows x 24 cols)
   │
   ▼  python/data_cleaning.py
data/retail_customer_sales_cleaned.csv (7,000 rows x 37 cols)
   ├──► python/analysis.py   ──► reports/kpis.json, reports/charts/*.png, reports/business_insights.md
   ├──► python/validate.py   ──► SQLite star-schema cross-checks, data_quality_report.md, test_report.md
   ├──► sql/                 ──► Oracle 12c+ star schema (RETAIL_SALES, DIM_PRODUCT, DIM_CUSTOMER) & 16 queries
   └──► powerbi/             ──► DAX calendar & measures, layout spec, custom theme.json
```

---

## Data Cleaning & Feature Engineering (`python/data_cleaning.py`)

Raw exports (`7,084` records) contained mixed date formats, format-masked duplicate transactions, demographic outliers, missing discount rates, and negative delivery lead times. Every remediation is logged to `reports/cleaning_log.json`:

1. **Format Canonicalization:** Normalized `Gender` (`M`/`F`/case variants -> `Male`/`Female`), derived canonical `Region` (`North`, `South`, `East`, `West`) from the 16 Indian states, and parsed 4 date patterns (`%Y-%m-%d`, `%d-%b-%Y`, `%d/%m/%Y`, `%m-%d-%Y`).
2. **Cross-Format Deduplication:** Removed `84` duplicate records (`61` exact + `23` formatting duplicates), restoring exactly `7,000` unique `transaction_id` records with zero revenue distortion.
3. **Customer-History Recovery:** Restored `146` missing/out-of-range `Age` values (`-12`, `999`, etc.) and `248` missing/extreme `Income` spikes (`> 300,000`) directly from valid records of the same `customer_id`, with global customer median fallback for `6` unrecorded rows.
4. **Mathematical Discount Recovery:** Reconstructed `76` missing or out-of-bounds `Discount` entries (`-0.2` to `2.0`) from `1 - Sales / (Quantity * Unit_Price)`.
5. **Logistics Integrity:** Nullified `15` invalid `Delivery_Date` rows preceding `Order_Date` instead of fabricating dates; retained `Customer_Rating` nulls (`420`) to preserve an unbiased rating mean.
6. **Analytical Enrichment:** Added `delivery_days`, `order_quarter`, `year_month`, `product_id`, `gross_amount`, `discount_amount`, `profit_margin_pct`, `age_group`, `income_bracket`, and `is_returned`.

---

## Oracle SQL Implementation (`sql/`)

- [`sql/create_tables.sql`](sql/create_tables.sql): Defines `RETAIL_SALES_STG` staging, `DIM_PRODUCT` (`25` SKUs), `DIM_CUSTOMER` (`1,576` customers), and the `RETAIL_SALES` fact table with primary/foreign keys, domain `CHECK` constraints, and B-tree indexes.
- [`sql/sales_analysis_queries.sql`](sql/sales_analysis_queries.sql): 16 analytical queries covering KPIs, MoM growth (`LAG`), cumulative totals (`SUM() OVER`), `RANK()` / `DENSE_RANK()`, demographic spend, payment mix, delivery SLA, `HAVING` loyalty cohorts, and `CASE` order tiers.
- [`sql/import_instructions.md`](sql/import_instructions.md): Step-by-step SQL Developer CSV import and verification guide (plus `sql/sample_inserts.sql` for quick smoke tests).

---

## Power BI Specification (`powerbi/`)

- [`powerbi/dax_measures.md`](powerbi/dax_measures.md): `DimDate` (`2023-01-01` to `2024-12-31`), time-intelligence (`MoM %`, `YoY %`, `Cumulative Revenue`), profitability, return-rate, and SLA DAX measures.
- [`powerbi/dashboard_guide.md`](powerbi/dashboard_guide.md): Power Query type mappings, `Category` & `Geography` drill-down hierarchies, `1280 x 720` pixel layout coordinates, and reconciliation benchmarks.
- [`powerbi/theme.json`](powerbi/theme.json): Slate/Teal dark-mode theme palette.

---

## Automated Validation (`python/validate.py`)

Running `python python/validate.py` executes **28 automated assertions** covering schema integrity, mathematical reconciliation (`raw - duplicates = cleaned`), and an in-memory SQLite mirror of the Oracle star schema. All **28/28 checks pass** (`reports/test_report.md`).

---

## Quick Start

```bash
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

python python/data_cleaning.py    # Clean raw CSV -> retail_customer_sales_cleaned.csv
python python/analysis.py         # Generate kpis.json, 8 charts, business_insights.md
python python/validate.py         # Run 28 quality & SQL-mirror checks -> PASS/FAIL
```

Interactive walkthrough: open `notebooks/sales_analysis.ipynb`.

---

## Repository Structure

```text
Sales_Performance_Dashboard/
├── data/
│   ├── retail_customer_sales_raw.csv
│   └── retail_customer_sales_cleaned.csv
├── notebooks/
│   └── sales_analysis.ipynb
├── python/
│   ├── data_cleaning.py
│   ├── analysis.py
│   └── validate.py
├── sql/
│   ├── create_tables.sql
│   ├── import_instructions.md
│   ├── sales_analysis_queries.sql
│   └── sample_inserts.sql
├── powerbi/
│   ├── dax_measures.md
│   ├── dashboard_guide.md
│   └── theme.json
├── reports/
│   ├── charts/
│   ├── business_insights.md
│   ├── cleaning_log.json
│   ├── data_quality_report.md
│   ├── kpis.json
│   └── test_report.md
├── screenshots/
├── .gitignore
├── README.md
└── requirements.txt
```
