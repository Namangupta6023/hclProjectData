# Data Quality & Cleaning Audit Report

Source dataset: `data/retail_customer_sales_raw.csv` (`7,084` raw rows, `24` columns) -> `data/retail_customer_sales_cleaned.csv` (`7,000` cleaned rows, `37` columns).

## 1. Raw Dataset Issues & Remediation
| Issue Category | Raw Count | Remediation Applied |
|---|---:|---|
| Duplicate records (61 exact + 23 format-variant) | 84 | Standardized formatting first, then deduplicated on full record & `Transaction_ID` |
| Mixed date formats (`Order_Date` / `Delivery_Date`) | 483 / 469 | Parsed `%Y-%m-%d`, `%d-%b-%Y`, `%d/%m/%Y`, and `%m-%d-%Y` into ISO `YYYY-MM-DD` |
| Negative delivery lead times (`Delivery_Date < Order_Date`) | 15 | Nullified impossible delivery dates (`delivery_days` left NULL) |
| Missing `Delivery_Date` | 106 | Retained as NULL (never fabricated) |
| Non-standard `Region` spellings (NORTH, Nort, Sth, WEST, east, north, south, west) | 159 | Rebuilt canonically from `State` -> `Region` mapping |
| Non-standard `Gender` labels (F, FEMALE, M, MALE, female, male) | 267 | Normalized to `Male` / `Female` |
| Missing or out-of-range `Age` (`<18` or `>100`) | 142 missing + 6 invalid | Restored 146 values from same `Customer_ID` history |
| Missing or extreme `Income` (`> 300,000`) | 253 missing + 9 spikes | Restored 248 from `Customer_ID` history; 6 median fallback |
| Missing or invalid `Discount` (`<0` or `>1`) | 71 missing + 6 invalid | Recovered 76 exact rates via `1 - Sales / (Qty * Unit_Price)` |
| Missing `Customer_Rating` | 428 | Retained as NULL after dedup (420 rows) to keep average rating unbiased |
| Missing `Satisfaction_Level` | 179 | Labeled `Unknown` after dedup (175 rows) for clean BI slicing |

## 2. Revenue Reconciliation Bridge
| Stage | Amount (INR) |
|---|---:|
| Raw total `Sales` (7,084 rows) | 77,519,271.09 |
| Less duplicate transactions removed (84 rows) | -788,081.82 |
| Net rounding/recalculation adjustment | -0.00 |
| **Cleaned total `sales_amount` (7,000 rows)** | **76,731,189.27** |

## 3. Post-Cleaning Schema & Constraint Verification
| # | Check | Status | Detail |
|---|---|---|---|
| Q01 | Zero exact duplicate rows | PASS | 0 duplicates |
| Q02 | Primary key transaction_id is unique | PASS | 7,000 unique |
| Q03 | Zero missing values in required columns | PASS | 0 missing |
| Q04 | All order_date values valid ISO YYYY-MM-DD | PASS | 0 invalid |
| Q05 | All recorded delivery dates >= order date | PASS | 6,880 recorded |
| Q06 | All customer ages within [18, 100] | PASS | min=18, max=72 |
| Q07 | All customer incomes in plausible range (0, 300k] | PASS | max=286,876.47 |
| Q08 | All gender values standardized (Male/Female) | PASS |  |
| Q09 | All regions standardized (North/South/East/West) | PASS |  |
| Q10 | Customer dimensions consistent per customer_id | PASS |  |
| Q11 | All quantities and unit prices strictly positive | PASS |  |
| Q12 | All discount rates within [0, 1] | PASS | range=[0.00, 0.50] |
| Q13 | sales_amount matches Quantity * Unit_Price * (1 - Discount) | PASS |  |
| Q14 | profit_amount matches sales_amount - cost_amount | PASS |  |
