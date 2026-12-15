"""Automated data-quality validation and SQL cross-verification suite.

Reads:
  - ``data/retail_customer_sales_cleaned.csv``
  - ``reports/cleaning_log.json``
  - ``reports/kpis.json``

Executes schema/integrity checks plus an in-memory SQLite star-schema mirror
and writes:
  - ``reports/data_quality_report.md``
  - ``reports/test_report.md``
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = PROJECT_ROOT / "data" / "retail_customer_sales_cleaned.csv"
LOG_PATH = PROJECT_ROOT / "reports" / "cleaning_log.json"
KPIS_PATH = PROJECT_ROOT / "reports" / "kpis.json"
DQ_REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_report.md"
TEST_REPORT_PATH = PROJECT_ROOT / "reports" / "test_report.md"

VALID_REGIONS = {"North", "South", "East", "West"}
VALID_GENDERS = {"Male", "Female"}
TOLERANCE = 0.001  # 0.1% relative tolerance


def within_tolerance(actual: float, expected: float) -> bool:
    """Return True if actual is within 0.1% of expected."""
    return abs(actual - expected) <= TOLERANCE * max(abs(expected), 1e-9)


def run_validation() -> int:
    """Execute all data-quality and SQL cross-validation checks."""
    df = pd.read_csv(CLEAN_PATH)
    audit: dict[str, Any] = json.loads(LOG_PATH.read_text(encoding="utf-8"))
    kpis: dict[str, Any] = json.loads(KPIS_PATH.read_text(encoding="utf-8"))

    checks: list[tuple[str, bool, str]] = []

    def record(name: str, passed: bool, detail: str = "") -> None:
        checks.append((name, bool(passed), detail))

    # --- A. Data Quality & Integrity Checks ---
    record("Zero exact duplicate rows", df.duplicated().sum() == 0, f"{int(df.duplicated().sum())} duplicates")
    record("Primary key transaction_id is unique", df["transaction_id"].is_unique, f"{df['transaction_id'].nunique():,} unique")

    required_cols = [
        "transaction_id", "order_date", "customer_id", "age", "gender", "income",
        "customer_segment", "region", "state", "city", "product_id", "product_name",
        "product_category", "quantity", "unit_price", "discount_rate", "sales_amount",
        "cost_amount", "profit_amount", "payment_method", "delivery_mode", "returned",
    ]
    missing_req = int(df[required_cols].isna().sum().sum())
    record("Zero missing values in required columns", missing_req == 0, f"{missing_req} missing")

    order_dt = pd.to_datetime(df["order_date"], format="%Y-%m-%d", errors="coerce")
    delivery_dt = pd.to_datetime(df["delivery_date"], format="%Y-%m-%d", errors="coerce")
    record("All order_date values valid ISO YYYY-MM-DD", order_dt.notna().all(), f"{int(order_dt.isna().sum())} invalid")

    valid_deliv_mask = df["delivery_date"].notna()
    deliv_ge_order = (delivery_dt[valid_deliv_mask] >= order_dt[valid_deliv_mask]).all()
    record("All recorded delivery dates >= order date", deliv_ge_order, f"{int(valid_deliv_mask.sum()):,} recorded")

    record("All customer ages within [18, 100]", df["age"].between(18, 100).all(), f"min={df['age'].min()}, max={df['age'].max()}")
    record("All customer incomes in plausible range (0, 300k]", df["income"].gt(0).all() and df["income"].le(300_000).all(), f"max={df['income'].max():,.2f}")
    record("All gender values standardized (Male/Female)", df["gender"].isin(VALID_GENDERS).all())
    record("All regions standardized (North/South/East/West)", df["region"].isin(VALID_REGIONS).all())
    record("Customer dimensions consistent per customer_id", (df.groupby("customer_id")[["age", "gender", "income"]].nunique().max() == 1).all())

    record("All quantities and unit prices strictly positive", (df["quantity"] > 0).all() and (df["unit_price"] > 0).all())
    record("All discount rates within [0, 1]", df["discount_rate"].between(0.0, 1.0).all(), f"range=[{df['discount_rate'].min():.2f}, {df['discount_rate'].max():.2f}]")

    calc_sales = (df["quantity"] * df["unit_price"] * (1.0 - df["discount_rate"])).round(2)
    sales_ok = ((df["sales_amount"] - calc_sales).abs() <= 0.05).all()
    record("sales_amount matches Quantity * Unit_Price * (1 - Discount)", sales_ok)

    profit_ok = ((df["profit_amount"] - (df["sales_amount"] - df["cost_amount"])).abs() <= 0.01).all()
    record("profit_amount matches sales_amount - cost_amount", profit_ok)

    # --- B. Reconciliation Bridge ---
    bridge = audit["sales_reconciliation_bridge"]
    bridge_total = bridge["raw_total_sales"] - bridge["minus_duplicate_sales"] + bridge["net_sales_adjustment"]
    record(
        "Sales reconciliation bridge balances raw -> cleaned",
        within_tolerance(bridge_total, df["sales_amount"].sum()),
        f"bridge={bridge_total:,.2f} vs cleaned={df['sales_amount'].sum():,.2f}",
    )

    # --- C. SQLite Star-Schema Mirror Cross-Validation ---
    con = sqlite3.connect(":memory:")
    dim_product = df[["product_id", "product_name", "product_category"]].drop_duplicates()
    dim_customer = df[["customer_id", "age", "age_group", "gender", "income", "income_bracket"]].drop_duplicates()
    fact_cols = [
        "transaction_id", "order_date", "delivery_date", "delivery_days", "year_month",
        "customer_id", "product_id", "customer_segment", "region", "state", "city",
        "quantity", "unit_price", "gross_amount", "discount_rate", "discount_amount",
        "sales_amount", "cost_amount", "profit_amount", "payment_method", "delivery_mode",
        "customer_rating", "satisfaction_level", "returned", "is_returned",
    ]
    dim_product.to_sql("dim_product", con, index=False)
    dim_customer.to_sql("dim_customer", con, index=False)
    df[fact_cols].to_sql("retail_sales", con, index=False)

    def sql_df(query: str) -> pd.DataFrame:
        return pd.read_sql_query(query, con)

    kpi_sql = sql_df(
        """
        SELECT SUM(sales_amount) AS rev,
               SUM(profit_amount) AS prof,
               COUNT(DISTINCT transaction_id) AS ord,
               SUM(quantity) AS qty,
               COUNT(DISTINCT customer_id) AS cust,
               SUM(sales_amount) * 1.0 / COUNT(DISTINCT transaction_id) AS aov,
               100.0 * AVG(is_returned) AS ret_pct
        FROM retail_sales
        """
    ).iloc[0]

    record("SQL mirror: total revenue matches Python KPIs", within_tolerance(float(kpi_sql["rev"]), kpis["total_revenue"]), f"{kpi_sql['rev']:,.2f}")
    record("SQL mirror: total profit matches Python KPIs", within_tolerance(float(kpi_sql["prof"]), kpis["total_profit"]), f"{kpi_sql['prof']:,.2f}")
    record("SQL mirror: distinct orders match Python KPIs", int(kpi_sql["ord"]) == kpis["total_orders"], f"{int(kpi_sql['ord']):,}")
    record("SQL mirror: total quantity matches Python KPIs", int(kpi_sql["qty"]) == kpis["total_quantity"], f"{int(kpi_sql['qty']):,}")
    record("SQL mirror: unique customers match Python KPIs", int(kpi_sql["cust"]) == kpis["total_customers"], f"{int(kpi_sql['cust']):,}")
    record("SQL mirror: AOV matches Python KPIs", within_tolerance(float(kpi_sql["aov"]), kpis["average_order_value"]), f"{kpi_sql['aov']:,.2f}")
    record("SQL mirror: return rate matches Python KPIs", within_tolerance(float(kpi_sql["ret_pct"]), kpis["return_rate_pct"]), f"{kpi_sql['ret_pct']:.2f}%")

    monthly_sql = sql_df("SELECT year_month, SUM(sales_amount) AS rev FROM retail_sales GROUP BY year_month ORDER BY year_month")
    monthly_ok = len(monthly_sql) == 24 and all(
        within_tolerance(float(r.rev), kpis["monthly_revenue"][r.year_month]) for r in monthly_sql.itertuples()
    )
    record("SQL mirror: all 24 monthly revenues match Python", monthly_ok, f"{len(monthly_sql)} months checked")

    cat_sql = sql_df(
        """
        SELECT p.product_category, SUM(s.sales_amount) AS rev
        FROM retail_sales s JOIN dim_product p ON p.product_id = s.product_id
        GROUP BY p.product_category
        """
    )
    cat_ok = all(within_tolerance(float(r.rev), kpis["category_revenue"][r.product_category]) for r in cat_sql.itertuples())
    record("SQL mirror: category revenues match Python (via JOIN)", cat_ok)

    reg_sql = sql_df("SELECT region, SUM(sales_amount) AS rev FROM retail_sales GROUP BY region")
    reg_ok = all(within_tolerance(float(r.rev), kpis["region_revenue"][r.region]) for r in reg_sql.itertuples())
    record("SQL mirror: regional revenues match Python", reg_ok)

    seg_sql = sql_df("SELECT customer_segment, SUM(sales_amount) AS rev FROM retail_sales GROUP BY customer_segment")
    seg_ok = all(within_tolerance(float(r.rev), kpis["segment_revenue"][r.customer_segment]) for r in seg_sql.itertuples())
    record("SQL mirror: customer segment revenues match Python", seg_ok)

    top_sql = sql_df(
        """
        SELECT p.product_name, SUM(s.sales_amount) AS rev
        FROM retail_sales s JOIN dim_product p ON p.product_id = s.product_id
        GROUP BY p.product_name ORDER BY rev DESC LIMIT 10
        """
    )
    record("SQL mirror: top-10 product ranking matches Python", list(top_sql["product_name"]) == list(kpis["top10_products"]))

    cum_sql = sql_df(
        """
        SELECT year_month, SUM(SUM(sales_amount)) OVER (ORDER BY year_month) AS running_total
        FROM retail_sales GROUP BY year_month ORDER BY year_month
        """
    )
    record(
        "SQL mirror: cumulative running total equals total revenue",
        within_tolerance(float(cum_sql["running_total"].iloc[-1]), kpis["total_revenue"]),
    )

    failures = [c for c in checks if not c[1]]

    # --- Write Data Quality Report ---
    mv = audit["raw_missing_counts"]
    dq_lines = [
        "# Data Quality & Cleaning Audit Report",
        "",
        "Source dataset: `data/retail_customer_sales_raw.csv` (`7,084` raw rows, `24` columns) -> "
        "`data/retail_customer_sales_cleaned.csv` (`7,000` cleaned rows, `37` columns).",
        "",
        "## 1. Raw Dataset Issues & Remediation",
        "| Issue Category | Raw Count | Remediation Applied |",
        "|---|---:|---|",
        f"| Duplicate records (61 exact + 23 format-variant) | {audit['removed_duplicate_rows']} | Standardized formatting first, then deduplicated on full record & `Transaction_ID` |",
        f"| Mixed date formats (`Order_Date` / `Delivery_Date`) | {audit['raw_non_iso_order_dates']} / {audit['raw_non_iso_delivery_dates']} | Parsed `%Y-%m-%d`, `%d-%b-%Y`, `%d/%m/%Y`, and `%m-%d-%Y` into ISO `YYYY-MM-DD` |",
        f"| Negative delivery lead times (`Delivery_Date < Order_Date`) | {audit['negative_delivery_dates_nullified']} | Nullified impossible delivery dates (`delivery_days` left NULL) |",
        f"| Missing `Delivery_Date` | {mv.get('Delivery_Date', 0)} | Retained as NULL (never fabricated) |",
        f"| Non-standard `Region` spellings ({', '.join(audit['raw_invalid_region_variants'])}) | {audit['region_rows_standardized']} | Rebuilt canonically from `State` -> `Region` mapping |",
        f"| Non-standard `Gender` labels ({', '.join(audit['raw_nonstandard_gender_variants'])}) | {audit['gender_rows_standardized']} | Normalized to `Male` / `Female` |",
        f"| Missing or out-of-range `Age` (`<18` or `>100`) | {mv.get('Age', 0)} missing + {audit['raw_invalid_age_rows']} invalid | Restored {audit['age_values_repaired_from_customer_history']} values from same `Customer_ID` history |",
        f"| Missing or extreme `Income` (`> 300,000`) | {mv.get('Income', 0)} missing + {audit['raw_extreme_income_rows']} spikes | Restored {audit['income_values_repaired_from_customer_history']} from `Customer_ID` history; {audit['income_values_imputed_global_median']} median fallback |",
        f"| Missing or invalid `Discount` (`<0` or `>1`) | {mv.get('Discount', 0)} missing + {audit['raw_invalid_discount_rows']} invalid | Recovered {audit['discount_values_recovered_from_sales']} exact rates via `1 - Sales / (Qty * Unit_Price)` |",
        f"| Missing `Customer_Rating` | {mv.get('Customer_Rating', 0)} | Retained as NULL after dedup ({audit['missing_customer_rating_retained_null']} rows) to keep average rating unbiased |",
        f"| Missing `Satisfaction_Level` | {mv.get('Satisfaction_Level', 0)} | Labeled `Unknown` after dedup ({audit['missing_satisfaction_labeled_unknown']} rows) for clean BI slicing |",
        "",
        "## 2. Revenue Reconciliation Bridge",
        "| Stage | Amount (INR) |",
        "|---|---:|",
        f"| Raw total `Sales` (7,084 rows) | {bridge['raw_total_sales']:,.2f} |",
        f"| Less duplicate transactions removed (84 rows) | -{bridge['minus_duplicate_sales']:,.2f} |",
        f"| Net rounding/recalculation adjustment | {bridge['net_sales_adjustment']:+,.2f} |",
        f"| **Cleaned total `sales_amount` (7,000 rows)** | **{bridge['cleaned_total_sales']:,.2f}** |",
        "",
        "## 3. Post-Cleaning Schema & Constraint Verification",
        "| # | Check | Status | Detail |",
        "|---|---|---|---|",
    ]
    for idx, (name, ok, detail) in enumerate(checks[:14], start=1):
        dq_lines.append(f"| Q{idx:02d} | {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
    DQ_REPORT_PATH.write_text("\n".join(dq_lines) + "\n", encoding="utf-8")

    # --- Write Test Report ---
    tr_lines = [
        "# Automated Test & Cross-Validation Report",
        "",
        f"Executed by `python/validate.py` — **{len(checks) - len(failures)} PASS, {len(failures)} FAIL** (out of {len(checks)} checks).",
        "",
        "## 1. Automated Verification Matrix",
        "| ID | Check | Result | Detail |",
        "|---|---|---|---|",
    ]
    for idx, (name, ok, detail) in enumerate(checks, start=1):
        tr_lines.append(f"| T{idx:02d} | {name} | **{'PASS' if ok else 'FAIL'}** | {detail} |")

    tr_lines.extend(
        [
            "",
            "> **Note on Oracle & Power BI verification:** Automated SQL checks run against an in-memory SQLite mirror of the "
            "Oracle star schema (`dim_product`, `dim_customer`, `retail_sales`). Execute `sql/sales_analysis_queries.sql` and "
            "build `powerbi/` locally to populate the final two columns below (tolerance: +/- 0.1%).",
            "",
            "## 2. Cross-Platform Reconciliation Matrix",
            "| Metric | Python (Cleaned) | SQLite Mirror | Oracle SQL | Power BI |",
            "|---|---:|---:|---:|---:|",
            f"| Net Revenue (INR) | {kpis['total_revenue']:,.2f} | {kpi_sql['rev']:,.2f} | ______ | ______ |",
            f"| Total Profit (INR) | {kpis['total_profit']:,.2f} | {kpi_sql['prof']:,.2f} | ______ | ______ |",
            f"| Total Transactions | {kpis['total_orders']:,} | {int(kpi_sql['ord']):,} | ______ | ______ |",
            f"| Total Units Sold | {kpis['total_quantity']:,} | {int(kpi_sql['qty']):,} | ______ | ______ |",
            f"| Average Order Value (INR) | {kpis['average_order_value']:,.2f} | {kpi_sql['aov']:,.2f} | ______ | ______ |",
            f"| Unique Customers | {kpis['total_customers']:,} | {int(kpi_sql['cust']):,} | ______ | ______ |",
            f"| Return Rate (%) | {kpis['return_rate_pct']:.2f}% | {kpi_sql['ret_pct']:.2f}% | ______ | ______ |",
        ]
    )
    TEST_REPORT_PATH.write_text("\n".join(tr_lines) + "\n", encoding="utf-8")

    print(f"Validation summary: {len(checks) - len(failures)} PASS / {len(failures)} FAIL")
    for idx, (name, ok, detail) in enumerate(checks, start=1):
        print(f"  T{idx:02d} [{'PASS' if ok else 'FAIL'}] {name}" + (f" ({detail})" if detail else ""))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run_validation())
