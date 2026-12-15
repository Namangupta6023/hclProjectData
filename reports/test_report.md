# Automated Test & Cross-Validation Report

Executed by `python/validate.py` — **28 PASS, 0 FAIL** (out of 28 checks).

## 1. Automated Verification Matrix
| ID | Check | Result | Detail |
|---|---|---|---|
| T01 | Zero exact duplicate rows | **PASS** | 0 duplicates |
| T02 | Primary key transaction_id is unique | **PASS** | 7,000 unique |
| T03 | Zero missing values in required columns | **PASS** | 0 missing |
| T04 | All order_date values valid ISO YYYY-MM-DD | **PASS** | 0 invalid |
| T05 | All recorded delivery dates >= order date | **PASS** | 6,880 recorded |
| T06 | All customer ages within [18, 100] | **PASS** | min=18, max=72 |
| T07 | All customer incomes in plausible range (0, 300k] | **PASS** | max=286,876.47 |
| T08 | All gender values standardized (Male/Female) | **PASS** |  |
| T09 | All regions standardized (North/South/East/West) | **PASS** |  |
| T10 | Customer dimensions consistent per customer_id | **PASS** |  |
| T11 | All quantities and unit prices strictly positive | **PASS** |  |
| T12 | All discount rates within [0, 1] | **PASS** | range=[0.00, 0.50] |
| T13 | sales_amount matches Quantity * Unit_Price * (1 - Discount) | **PASS** |  |
| T14 | profit_amount matches sales_amount - cost_amount | **PASS** |  |
| T15 | Sales reconciliation bridge balances raw -> cleaned | **PASS** | bridge=76,731,189.27 vs cleaned=76,731,189.27 |
| T16 | SQL mirror: total revenue matches Python KPIs | **PASS** | 76,731,189.27 |
| T17 | SQL mirror: total profit matches Python KPIs | **PASS** | 25,127,882.66 |
| T18 | SQL mirror: distinct orders match Python KPIs | **PASS** | 7,000 |
| T19 | SQL mirror: total quantity matches Python KPIs | **PASS** | 21,068 |
| T20 | SQL mirror: unique customers match Python KPIs | **PASS** | 1,576 |
| T21 | SQL mirror: AOV matches Python KPIs | **PASS** | 10,961.60 |
| T22 | SQL mirror: return rate matches Python KPIs | **PASS** | 12.57% |
| T23 | SQL mirror: all 24 monthly revenues match Python | **PASS** | 24 months checked |
| T24 | SQL mirror: category revenues match Python (via JOIN) | **PASS** |  |
| T25 | SQL mirror: regional revenues match Python | **PASS** |  |
| T26 | SQL mirror: customer segment revenues match Python | **PASS** |  |
| T27 | SQL mirror: top-10 product ranking matches Python | **PASS** |  |
| T28 | SQL mirror: cumulative running total equals total revenue | **PASS** |  |

> **Note on Oracle & Power BI verification:** Automated SQL checks run against an in-memory SQLite mirror of the Oracle star schema (`dim_product`, `dim_customer`, `retail_sales`). Execute `sql/sales_analysis_queries.sql` and build `powerbi/` locally to populate the final two columns below (tolerance: +/- 0.1%).

## 2. Cross-Platform Reconciliation Matrix
| Metric | Python (Cleaned) | SQLite Mirror | Oracle SQL | Power BI |
|---|---:|---:|---:|---:|
| Net Revenue (INR) | 76,731,189.27 | 76,731,189.27 | ______ | ______ |
| Total Profit (INR) | 25,127,882.66 | 25,127,882.66 | ______ | ______ |
| Total Transactions | 7,000 | 7,000 | ______ | ______ |
| Total Units Sold | 21,068 | 21,068 | ______ | ______ |
| Average Order Value (INR) | 10,961.60 | 10,961.60 | ______ | ______ |
| Unique Customers | 1,576 | 1,576 | ______ | ______ |
| Return Rate (%) | 12.57% | 12.57% | ______ | ______ |
