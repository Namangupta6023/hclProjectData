"""Retail customer sales data cleaning and enrichment pipeline.

Reads ``data/retail_customer_sales_raw.csv``, standardizes formats, repairs
recoverably corrupt fields, removes duplicate records, derives analytical
dimensions, and exports:
  - ``data/retail_customer_sales_cleaned.csv``
  - ``reports/cleaning_log.json``
  - ``sql/sample_inserts.sql``
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = PROJECT_ROOT / "data" / "retail_customer_sales_raw.csv"
CLEAN_DATA_PATH = PROJECT_ROOT / "data" / "retail_customer_sales_cleaned.csv"
CLEANING_LOG_PATH = PROJECT_ROOT / "reports" / "cleaning_log.json"
SAMPLE_INSERTS_PATH = PROJECT_ROOT / "sql" / "sample_inserts.sql"

STATE_REGION_MAP: dict[str, str] = {
    "Delhi": "North",
    "Haryana": "North",
    "Punjab": "North",
    "Uttar Pradesh": "North",
    "Andhra Pradesh": "South",
    "Karnataka": "South",
    "Kerala": "South",
    "Tamil Nadu": "South",
    "Bihar": "East",
    "Jharkhand": "East",
    "Odisha": "East",
    "West Bengal": "East",
    "Goa": "West",
    "Gujarat": "West",
    "Maharashtra": "West",
    "Rajasthan": "West",
}

GENDER_NORMALIZATION: dict[str, str] = {
    "male": "Male",
    "m": "Male",
    "female": "Female",
    "f": "Female",
}

KNOWN_DATE_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d",
    "%d-%b-%Y",
    "%d/%m/%Y",
    "%m-%d-%Y",
)

TEXT_COLUMNS: tuple[str, ...] = (
    "Transaction_ID",
    "Customer_ID",
    "Order_Date",
    "Delivery_Date",
    "Gender",
    "Region",
    "State",
    "City",
    "Customer_Segment",
    "Product_Category",
    "Product",
    "Payment_Method",
    "Delivery_Mode",
    "Satisfaction_Level",
    "Returned",
)

MAX_PLAUSIBLE_INCOME = 300_000.0
MIN_CUSTOMER_AGE = 18
MAX_CUSTOMER_AGE = 100


def parse_mixed_date(series: pd.Series) -> pd.Series:
    """Parse a date Series across the observed ISO, slash, US, and month-abbr formats."""
    parsed = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")
    remaining = series.notna()
    cleaned_text = series.astype("string").str.strip()

    for fmt in KNOWN_DATE_FORMATS:
        if not remaining.any():
            break
        attempt = pd.to_datetime(cleaned_text[remaining], format=fmt, errors="coerce")
        matched = attempt.notna()
        parsed.loc[attempt.index[matched]] = attempt[matched]
        remaining = parsed.isna() & series.notna()

    return parsed


def profile_raw_dataset(raw: pd.DataFrame) -> dict[str, Any]:
    """Capture baseline data-quality metrics prior to any modifications."""
    order_iso = pd.to_datetime(raw["Order_Date"], format="%Y-%m-%d", errors="coerce")
    delivery_iso = pd.to_datetime(raw["Delivery_Date"], format="%Y-%m-%d", errors="coerce")
    valid_regions = set(STATE_REGION_MAP.values())
    raw_regions = raw["Region"].dropna().astype(str).str.strip()
    raw_genders = raw["Gender"].dropna().astype(str).str.strip()

    return {
        "raw_rows": int(len(raw)),
        "raw_columns": int(raw.shape[1]),
        "raw_unique_transactions": int(raw["Transaction_ID"].nunique()),
        "raw_exact_duplicate_rows": int(raw.duplicated().sum()),
        "raw_duplicate_transaction_ids": int(raw["Transaction_ID"].duplicated().sum()),
        "raw_total_sales": round(float(raw["Sales"].sum()), 2),
        "raw_total_profit": round(float(raw["Profit"].sum()), 2),
        "raw_missing_counts": {col: int(cnt) for col, cnt in raw.isna().sum().items() if cnt > 0},
        "raw_non_iso_order_dates": int(order_iso.isna().sum()),
        "raw_non_iso_delivery_dates": int((delivery_iso.isna() & raw["Delivery_Date"].notna()).sum()),
        "raw_invalid_region_rows": int((~raw_regions.isin(valid_regions)).sum()),
        "raw_invalid_region_variants": sorted(raw_regions[~raw_regions.isin(valid_regions)].unique().tolist()),
        "raw_nonstandard_gender_rows": int((~raw_genders.isin({"Male", "Female"})).sum()),
        "raw_nonstandard_gender_variants": sorted(raw_genders[~raw_genders.isin({"Male", "Female"})].unique().tolist()),
        "raw_invalid_age_rows": int(((raw["Age"] < MIN_CUSTOMER_AGE) | (raw["Age"] > MAX_CUSTOMER_AGE)).sum()),
        "raw_extreme_income_rows": int((raw["Income"] > MAX_PLAUSIBLE_INCOME).sum()),
        "raw_invalid_discount_rows": int(((raw["Discount"] < 0) | (raw["Discount"] > 1)).sum()),
    }


def assign_age_group(age: pd.Series) -> pd.Series:
    """Bucket integer customer ages into standard demographic bands."""
    bins = [17, 25, 35, 45, 55, 120]
    labels = ["18-25", "26-35", "36-45", "46-55", "56+"]
    return pd.cut(age, bins=bins, labels=labels).astype(str)


def assign_income_bracket(income: pd.Series) -> pd.Series:
    """Classify annual customer income (INR) into four analytical tiers."""
    bins = [-1, 35_000, 60_000, 90_000, float("inf")]
    labels = ["< 35K", "35K-60K", "60K-90K", "90K+"]
    return pd.cut(income, bins=bins, labels=labels).astype(str)


def sql_literal(value: Any) -> str:
    """Format a Python/pandas scalar as a safe Oracle SQL literal."""
    if pd.isna(value):
        return "NULL"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        return f"{float(value):.2f}"
    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"


def write_sample_inserts(cleaned: pd.DataFrame, limit: int = 10) -> None:
    """Write ready-to-run Oracle staging INSERT statements for quick verification."""
    lines = [
        "-- Sample staging inserts (first 10 cleaned transactions) for RETAIL_SALES_STG.",
        "-- For full data loads, import data/retail_customer_sales_cleaned.csv via SQL Developer.",
        "",
    ]
    for row in cleaned.head(limit).itertuples(index=False):
        formatted_vals = ", ".join(sql_literal(v) for v in row)
        lines.append(f"INSERT INTO retail_sales_stg VALUES ({formatted_vals});")
    lines.extend(["", "COMMIT;", ""])
    SAMPLE_INSERTS_PATH.write_text("\n".join(lines), encoding="utf-8")


def run_cleaning_pipeline() -> tuple[pd.DataFrame, dict[str, Any]]:
    """Execute the full cleaning workflow and persist all outputs."""
    raw = pd.read_csv(RAW_DATA_PATH)
    audit = profile_raw_dataset(raw)
    df = raw.copy()

    # 1. Trim whitespace across text fields
    for col in TEXT_COLUMNS:
        mask = df[col].notna()
        df.loc[mask, col] = df.loc[mask, col].astype(str).str.strip()

    # 2. Standardize Gender and rebuild canonical Region from State
    df["Gender"] = df["Gender"].str.lower().map(GENDER_NORMALIZATION)
    region_before = df["Region"].copy()
    df["Region"] = df["State"].map(STATE_REGION_MAP)
    audit["region_rows_standardized"] = int((region_before != df["Region"]).sum())
    audit["gender_rows_standardized"] = int((raw["Gender"].astype(str).str.strip() != df["Gender"]).sum())

    # 3. Parse mixed date formats for Order_Date and Delivery_Date
    df["Order_Date"] = parse_mixed_date(df["Order_Date"])
    df["Delivery_Date"] = parse_mixed_date(df["Delivery_Date"])
    invalid_orders = df["Order_Date"].isna()
    audit["removed_invalid_order_date_rows"] = int(invalid_orders.sum())
    df = df[~invalid_orders].copy()

    # 4. Deduplicate after canonicalization (catches both exact & format-variant duplicates)
    dup_mask = df.duplicated(keep="first")
    audit["removed_duplicate_rows"] = int(dup_mask.sum())
    audit["removed_duplicate_sales"] = round(float(df.loc[dup_mask, "Sales"].sum()), 2)
    df = df[~dup_mask].copy()

    # Enforce uniqueness on Transaction_ID as a safeguard
    txn_dup_mask = df.duplicated(subset=["Transaction_ID"], keep="first")
    audit["removed_residual_txn_duplicates"] = int(txn_dup_mask.sum())
    df = df[~txn_dup_mask].copy()

    # 5. Sanitize Delivery_Date values earlier than Order_Date
    bad_delivery = df["Delivery_Date"].notna() & (df["Delivery_Date"] < df["Order_Date"])
    audit["negative_delivery_dates_nullified"] = int(bad_delivery.sum())
    df.loc[bad_delivery, "Delivery_Date"] = pd.NaT

    # 6. Recover missing/outlier Age from the same Customer_ID's valid records
    bad_age_mask = df["Age"].isna() | (df["Age"] < MIN_CUSTOMER_AGE) | (df["Age"] > MAX_CUSTOMER_AGE)
    valid_age_by_cust = (
        df.loc[~bad_age_mask].groupby("Customer_ID")["Age"].median()
    )
    df.loc[bad_age_mask, "Age"] = df.loc[bad_age_mask, "Customer_ID"].map(valid_age_by_cust)
    fallback_age = float(valid_age_by_cust.median())
    remaining_bad_age = df["Age"].isna()
    df.loc[remaining_bad_age, "Age"] = fallback_age
    df["Age"] = df["Age"].round().astype(int)
    audit["age_values_repaired_from_customer_history"] = int(bad_age_mask.sum() - remaining_bad_age.sum())
    audit["age_values_imputed_median_fallback"] = int(remaining_bad_age.sum())

    # 7. Recover missing/extreme Income from Customer_ID valid records, then median fallback
    bad_income_mask = df["Income"].isna() | (df["Income"] <= 0) | (df["Income"] > MAX_PLAUSIBLE_INCOME)
    valid_income_by_cust = (
        df.loc[~bad_income_mask].groupby("Customer_ID")["Income"].median()
    )
    df.loc[bad_income_mask, "Income"] = df.loc[bad_income_mask, "Customer_ID"].map(valid_income_by_cust)
    still_missing_income = df["Income"].isna()
    global_cust_median_income = round(float(valid_income_by_cust.median()), 2)
    df.loc[still_missing_income, "Income"] = global_cust_median_income
    df["Income"] = df["Income"].round(2)
    audit["income_values_repaired_from_customer_history"] = int(bad_income_mask.sum() - still_missing_income.sum())
    audit["income_values_imputed_global_median"] = int(still_missing_income.sum())

    # 8. Recover missing or out-of-range Discount from Sales = Quantity * Unit_Price * (1 - Discount)
    bad_discount_mask = df["Discount"].isna() | (df["Discount"] < 0) | (df["Discount"] > 1)
    gross_on_bad = df.loc[bad_discount_mask, "Quantity"] * df.loc[bad_discount_mask, "Unit_Price"]
    implied_discount = (1.0 - df.loc[bad_discount_mask, "Sales"] / gross_on_bad).round(2)
    df.loc[bad_discount_mask, "Discount"] = implied_discount.clip(0.0, 1.0)
    audit["discount_values_recovered_from_sales"] = int(bad_discount_mask.sum())

    # 9. Verify & standardize financial amounts
    recomputed_gross = (df["Quantity"] * df["Unit_Price"]).round(2)
    recomputed_sales = (recomputed_gross * (1.0 - df["Discount"])).round(2)
    sales_mismatch = (df["Sales"] - recomputed_sales).abs() > 0.05
    audit["sales_recalculated_rows"] = int(sales_mismatch.sum())
    df["Sales"] = recomputed_sales.where(sales_mismatch, df["Sales"]).round(2)
    df["Profit"] = (df["Sales"] - df["Cost"]).round(2)

    # 10. Handle Satisfaction_Level & Customer_Rating missingness transparently
    audit["missing_customer_rating_retained_null"] = int(df["Customer_Rating"].isna().sum())
    missing_sat = df["Satisfaction_Level"].isna()
    audit["missing_satisfaction_labeled_unknown"] = int(missing_sat.sum())
    df["Satisfaction_Level"] = df["Satisfaction_Level"].fillna("Unknown")

    # 11. Derive analytical columns and rename to clean snake_case
    df["order_year"] = df["Order_Date"].dt.year.astype(int)
    df["order_quarter"] = "Q" + df["Order_Date"].dt.quarter.astype(str)
    df["order_month"] = df["Order_Date"].dt.month.astype(int)
    df["month_name"] = df["Order_Date"].dt.strftime("%b")
    df["year_month"] = df["Order_Date"].dt.strftime("%Y-%m")

    delivery_days = (df["Delivery_Date"] - df["Order_Date"]).dt.days
    df["delivery_days"] = delivery_days.astype("Int64")

    products = sorted(df["Product"].unique())
    product_id_map = {name: f"PRD-{idx + 1:03d}" for idx, name in enumerate(products)}
    df["product_id"] = df["Product"].map(product_id_map)

    df["gross_amount"] = recomputed_gross
    df["discount_amount"] = (df["gross_amount"] - df["Sales"]).round(2)
    df["profit_margin_pct"] = (df["Profit"] / df["Sales"] * 100.0).round(2)
    df["age_group"] = assign_age_group(df["Age"])
    df["income_bracket"] = assign_income_bracket(df["Income"])
    df["is_returned"] = (df["Returned"] == "Yes").astype(int)

    df = df.sort_values(["Order_Date", "Transaction_ID"]).reset_index(drop=True)
    df["Order_Date"] = df["Order_Date"].dt.strftime("%Y-%m-%d")
    df["Delivery_Date"] = df["Delivery_Date"].dt.strftime("%Y-%m-%d")

    df["Customer_Rating"] = df["Customer_Rating"].astype("Int64")

    rename_map = {
        "Transaction_ID": "transaction_id",
        "Customer_ID": "customer_id",
        "Order_Date": "order_date",
        "Delivery_Date": "delivery_date",
        "Age": "age",
        "Gender": "gender",
        "Income": "income",
        "Region": "region",
        "State": "state",
        "City": "city",
        "Customer_Segment": "customer_segment",
        "Product_Category": "product_category",
        "Product": "product_name",
        "Quantity": "quantity",
        "Unit_Price": "unit_price",
        "Discount": "discount_rate",
        "Sales": "sales_amount",
        "Cost": "cost_amount",
        "Profit": "profit_amount",
        "Payment_Method": "payment_method",
        "Delivery_Mode": "delivery_mode",
        "Customer_Rating": "customer_rating",
        "Satisfaction_Level": "satisfaction_level",
        "Returned": "returned",
    }
    df = df.rename(columns=rename_map)

    ordered_cols = [
        "transaction_id",
        "order_date",
        "delivery_date",
        "delivery_days",
        "order_year",
        "order_quarter",
        "order_month",
        "month_name",
        "year_month",
        "customer_id",
        "age",
        "age_group",
        "gender",
        "income",
        "income_bracket",
        "customer_segment",
        "region",
        "state",
        "city",
        "product_id",
        "product_name",
        "product_category",
        "quantity",
        "unit_price",
        "gross_amount",
        "discount_rate",
        "discount_amount",
        "sales_amount",
        "cost_amount",
        "profit_amount",
        "profit_margin_pct",
        "payment_method",
        "delivery_mode",
        "customer_rating",
        "satisfaction_level",
        "returned",
        "is_returned",
    ]
    df = df[ordered_cols]
    df.to_csv(CLEAN_DATA_PATH, index=False)

    audit["cleaned_rows"] = int(len(df))
    audit["cleaned_columns"] = int(df.shape[1])
    audit["cleaned_total_sales"] = round(float(df["sales_amount"].sum()), 2)
    audit["cleaned_total_profit"] = round(float(df["profit_amount"].sum()), 2)
    audit["sales_reconciliation_bridge"] = {
        "raw_total_sales": audit["raw_total_sales"],
        "minus_duplicate_sales": audit["removed_duplicate_sales"],
        "net_sales_adjustment": round(
            audit["cleaned_total_sales"] - (audit["raw_total_sales"] - audit["removed_duplicate_sales"]), 2
        ),
        "cleaned_total_sales": audit["cleaned_total_sales"],
    }

    CLEANING_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CLEANING_LOG_PATH.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    write_sample_inserts(df)

    return df, audit


if __name__ == "__main__":
    cleaned_df, log_summary = run_cleaning_pipeline()
    print(f"Raw rows: {log_summary['raw_rows']:,} -> Cleaned rows: {log_summary['cleaned_rows']:,}")
    print(f"Duplicates removed: {log_summary['removed_duplicate_rows']:,}")
    print(f"Total Sales: INR {log_summary['cleaned_total_sales']:,.2f}")
    print(f"Total Profit: INR {log_summary['cleaned_total_profit']:,.2f}")
    print(f"Cleaned dataset saved to: {CLEAN_DATA_PATH}")
