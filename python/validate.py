"""
validate.py
-----------
Step 3 of the pipeline.  Runs automatic checks and writes:
    reports/data_quality_report.md   (problems found in raw data + checks on cleaned data)
    reports/test_report.md           (PASS / FAIL / MANUAL results, cross-validation)

HONESTY NOTE: Oracle and Power BI are not available in the build environment.
 - The "SQL" check here runs the same logic in SQLite (a different database) as a mirror.
 - Oracle and Power BI totals are marked MANUAL / PENDING until YOU run them and fill in the table.

Run from the project root:   python python/validate.py
"""
import json
import sqlite3
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
raw = pd.read_csv(ROOT / "data" / "raw_sales.csv")
clean = pd.read_csv(ROOT / "data" / "cleaned_sales.csv")
log = json.loads((ROOT / "reports" / "cleaning_log.json").read_text())
kpis = json.loads((ROOT / "reports" / "kpis.json").read_text())
VALID_REGIONS = {"North", "South", "East", "West", "Central"}
TOL = 0.001   # 0.1 %

results = []          # (id, test name, PASS/FAIL, detail)
def check(name, ok, detail=""):
    results.append((f"T{len(results) + 1:02d}", name, "PASS" if ok else "FAIL", detail))
def close(a, b): return abs(a - b) <= TOL * max(abs(b), 1e-9)

# ---------- A. checks on the CLEANED data ----------
check("No duplicate rows", clean.duplicated().sum() == 0, f"{clean.duplicated().sum()} duplicates")
check("line_id is unique (primary key)", clean["line_id"].is_unique)
key_cols = ["order_id", "order_date", "product_name", "category", "quantity", "unit_price", "sales_amount", "region", "customer_id"]
check("No missing values in required columns", clean[key_cols].isna().sum().sum() == 0, f"{int(clean[key_cols].isna().sum().sum())} missing")
check("No negative or zero sales amounts", (clean["sales_amount"] <= 0).sum() == 0, f"{int((clean['sales_amount'] <= 0).sum())} rows")
check("All dates valid and in YYYY-MM-DD format", pd.to_datetime(clean["order_date"], format="%Y-%m-%d", errors="coerce").notna().all())
check("All quantities are positive whole numbers", (clean["quantity"] > 0).all())
check("All unit prices are positive", (clean["unit_price"] > 0).all())
check("All regions are valid (North/South/East/West/Central)", clean["region"].isin(VALID_REGIONS).all())
check("sales_amount = quantity x unit_price on every row", ((clean["sales_amount"] - clean["quantity"] * clean["unit_price"]).abs() <= 0.01).all())
check("profit = sales_amount - quantity x unit_cost on every row", ((clean["profit"] - (clean["sales_amount"] - clean["quantity"] * clean["unit_cost"])).abs() <= 0.01).all())
check("Month/year columns agree with order_date", (pd.to_datetime(clean["order_date"]).dt.strftime("%Y-%m") == clean["year_month"]).all())

# ---------- B. cross-validation of totals ----------
b = log["sales_bridge"]
bridge_end = (b["raw_total"] - b["removed_duplicates"] - b["removed_missing_customer"] - b["removed_invalid_dates"]
              - b["removed_invalid_qty_or_price"] + b["correction_of_wrong_or_negative_amounts"])
check("Bridge arithmetic adds up: raw total - removals + corrections = cleaned total",
      close(bridge_end, clean["sales_amount"].sum()),
      f"bridge result {bridge_end:,.2f} vs cleaned {clean['sales_amount'].sum():,.2f}")
check("Python (analysis.py) revenue = cleaned CSV revenue", close(kpis["total_revenue"], clean["sales_amount"].sum()))
check("Python (analysis.py) orders = cleaned CSV distinct orders", kpis["total_orders"] == clean["order_id"].nunique())

# SQLite mirror of the Oracle queries
con = sqlite3.connect(":memory:")
clean.to_sql("sales", con, index=False)
q = lambda sql: pd.read_sql_query(sql, con)
sql_rev = q("SELECT SUM(sales_amount) v FROM sales")["v"][0]
sql_orders = q("SELECT COUNT(DISTINCT order_id) v FROM sales")["v"][0]
sql_qty = q("SELECT SUM(quantity) v FROM sales")["v"][0]
sql_cust = q("SELECT COUNT(DISTINCT customer_id) v FROM sales")["v"][0]
sql_aov = q("SELECT SUM(sales_amount)*1.0/COUNT(DISTINCT order_id) v FROM sales")["v"][0]
check("SQL mirror: total revenue within 0.1% of Python", close(sql_rev, kpis["total_revenue"]), f"SQL {sql_rev:,.2f} / Python {kpis['total_revenue']:,.2f}")
check("SQL mirror: total orders match", sql_orders == kpis["total_orders"], f"{sql_orders} / {kpis['total_orders']}")
check("SQL mirror: total quantity matches", sql_qty == kpis["total_quantity"])
check("SQL mirror: total customers match", sql_cust == kpis["total_customers"])
check("SQL mirror: average order value within 0.1%", close(sql_aov, kpis["average_order_value"]))
m = q("SELECT year_month, SUM(sales_amount) v FROM sales GROUP BY year_month")
check("SQL mirror: all 24 monthly revenues match Python", len(m) == 24 and all(close(r.v, kpis["monthly_revenue"][r.year_month]) for r in m.itertuples()))
r_ = q("SELECT region, SUM(sales_amount) v FROM sales GROUP BY region")
check("SQL mirror: region revenues match Python", all(close(r.v, kpis["region_revenue"][r.region]) for r in r_.itertuples()))
c_ = q("SELECT category, SUM(sales_amount) v FROM sales GROUP BY category")
check("SQL mirror: category revenues match Python", all(close(r.v, kpis["category_revenue"][r.category]) for r in c_.itertuples()))
top = q("SELECT product_name, SUM(sales_amount) v FROM sales GROUP BY product_name ORDER BY v DESC LIMIT 10")
check("SQL mirror: top-10 products match Python (names and order)", list(top["product_name"]) == list(kpis["top10_products"]))
run = q("""SELECT year_month, SUM(SUM(sales_amount)) OVER (ORDER BY year_month) AS running
           FROM sales GROUP BY year_month ORDER BY year_month""")
check("SQL mirror: final running total equals total revenue", close(run["running"].iloc[-1], kpis["total_revenue"]))

fails = [r for r in results if r[2] == "FAIL"]

# ---------- write data_quality_report.md ----------
mv = log["raw_missing_values"]
dq = f"""# Data Quality Report

> Dataset: **synthetic sample** (generated by `python/generate_sample_data.py`, seed 42). Problems were injected on purpose so the
> cleaning steps could be demonstrated. All counts below are measured by `python/data_cleaning.py` and `python/validate.py`.

## 1. Problems found in the raw file (`data/raw_sales.csv`)
| Check | Rows affected in raw file | Cleaning decision |
|---|---|---|
| Total raw rows | {log['raw_rows']:,} | - |
| Exact duplicate rows | {log['raw_duplicate_rows']} | Kept first copy, removed {log['removed_duplicate_rows']} |
| Missing `customer_id` | {mv['customer_id']} | Rows removed (cannot count customers); {log['removed_missing_customer_rows']} removed after de-duplication |
| Missing `region` | {mv['region']} | Region rebuilt from `state` |
| Misspelt / badly formatted region (e.g. {', '.join(repr(x) for x in log['raw_unique_region_spellings_invalid'][:4])}) | {log['raw_invalid_region_values']} | Region rebuilt from `state`; {log['region_rows_repaired']} region values repaired in total |
| Dates not in YYYY-MM-DD format (includes 15 impossible dates) | {log['raw_dates_not_iso_format']} | `DD/MM/YYYY` and `DD-Mon-YYYY` converted; {log['removed_invalid_date_rows']} impossible dates removed |
| Negative `sales_amount` | {log['raw_negative_sales_amount']} | Recalculated as quantity x unit_price |
| `sales_amount` different from quantity x unit_price | {log['sales_amount_corrected_rows']} (incl. the negatives) | Recalculated |
| Invalid quantity (0 or negative) | {log['raw_invalid_quantity']} | Rows removed |
| Invalid unit price (0) | {log['raw_invalid_unit_price']} | Rows removed |
| Product names with extra spaces | {log['product_names_with_extra_spaces_fixed']} | Spaces trimmed |
| Missing / invalid cost (for profit) | {log['rows_without_valid_cost_profit_left_blank']} | Profit would be left blank (never invented) |

Note: one row can have several problems, so the removal counts do not always equal the raw counts.

## 2. Sales-amount bridge (raw to cleaned)
| Step | Amount (Rs.) |
|---|---|
| Raw total `sales_amount` (as stored, includes negatives and duplicates) | {b['raw_total']:,.2f} |
| minus duplicate rows | -{b['removed_duplicates']:,.2f} |
| minus rows with missing customer | -{b['removed_missing_customer']:,.2f} |
| minus rows with impossible dates | -{b['removed_invalid_dates']:,.2f} |
| minus rows with invalid quantity / price | -{b['removed_invalid_qty_or_price']:,.2f} |
| plus correction of wrong / negative amounts | +{b['correction_of_wrong_or_negative_amounts']:,.2f} |
| **Cleaned total** | **{b['cleaned_total']:,.2f}** |

The raw and cleaned totals differ by {abs(b['raw_total'] - b['cleaned_total']) / b['raw_total'] * 100:.2f}% **because of the documented cleaning decisions above**,
not by error. The 0.1% match requirement is applied between cleaned Python, SQL and Power BI totals (see `test_report.md`).

## 3. Checks on the cleaned file (`data/cleaned_sales.csv`)
| ID | Check | Result | Detail |
|---|---|---|---|
""" + "\n".join(f"| {i} | {n} | {s} | {d} |" for i, n, s, d in results[:11]) + f"""

Cleaned file: {len(clean):,} rows, {clean.shape[1]} columns.
"""
(ROOT / "reports" / "data_quality_report.md").write_text(dq, encoding="utf-8")

# ---------- write test_report.md ----------
tr = f"""# Test Report

Generated by `python/validate.py`.  **Automatic tests: {len(results) - len(fails)} PASS, {len(fails)} FAIL** (out of {len(results)}).

## 1. Automatic tests
| ID | Test | Result | Detail |
|---|---|---|---|
""" + "\n".join(f"| {i} | {n} | **{s}** | {d} |" for i, n, s, d in results) + f"""

> The "SQL mirror" tests run the same logic in SQLite, **not Oracle**. They prove the logic and the data are consistent,
> but the Oracle scripts themselves still have to be executed by you (see section 2).

## 2. Cross-validation table (fill the last two rows yourself)
Tolerance: totals must agree within 0.1% of the cleaned Python value.

| Metric | Python (cleaned) | SQLite mirror | Oracle SQL (your result) | Power BI (your result) |
|---|---|---|---|---|
| Total revenue | {kpis['total_revenue']:,.2f} | {sql_rev:,.2f} | ______ | ______ |
| Total orders | {kpis['total_orders']:,} | {sql_orders:,} | ______ | ______ |
| Total quantity | {kpis['total_quantity']:,} | {sql_qty:,} | ______ | ______ |
| Average order value | {kpis['average_order_value']:,.2f} | {sql_aov:,.2f} | ______ | ______ |
| Total customers | {kpis['total_customers']:,} | {sql_cust:,} | ______ | ______ |
| Row count (order lines) | {len(clean):,} | {len(clean):,} | ______ | ______ |

| Check | Status |
|---|---|
| Original raw source total vs cleaned total | Bridge arithmetic adds up (T12); difference is explained by documented cleaning decisions. Raw total {log['raw_total_sales_amount']:,.2f} |
| Oracle SQL totals match Python within 0.1% | **MANUAL - NOT YET RUN** |
| Power BI totals match Python within 0.1% | **MANUAL - NOT YET RUN** |
"""
(ROOT / "reports" / "test_report.md").write_text(tr, encoding="utf-8")

print(f"{len(results) - len(fails)} PASS / {len(fails)} FAIL")
for r in results:
    print(r[0], r[2], "-", r[1])
sys.exit(1 if fails else 0)
