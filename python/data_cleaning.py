"""
data_cleaning.py
----------------
Step 1 of the pipeline.  Reads data/raw_sales.csv, cleans it, and writes:
    data/cleaned_sales.csv        (used by Oracle SQL and Power BI)
    reports/cleaning_log.json     (counts of every problem found / fixed)
    sql/sample_inserts.sql        (10 sample INSERT statements from the cleaned data)

Run from the project root:   python python/data_cleaning.py
"""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw_sales.csv"
CLEAN = ROOT / "data" / "cleaned_sales.csv"
LOG = ROOT / "reports" / "cleaning_log.json"

# Reference list used to repair the region column (region is derived from the state)
STATE_TO_REGION = {
    "Delhi": "North", "Punjab": "North", "Uttar Pradesh": "North", "Haryana": "North",
    "Karnataka": "South", "Tamil Nadu": "South", "Kerala": "South", "Telangana": "South",
    "West Bengal": "East", "Odisha": "East", "Bihar": "East",
    "Maharashtra": "West", "Gujarat": "West", "Rajasthan": "West",
    "Madhya Pradesh": "Central", "Chhattisgarh": "Central",
}
VALID_REGIONS = sorted(set(STATE_TO_REGION.values()))
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%b-%Y"]   # formats seen in the raw file


def parse_date(text):
    """Try each known date format; return NaT if none works (invalid date)."""
    for fmt in DATE_FORMATS:
        try:
            return pd.to_datetime(text, format=fmt)
        except (ValueError, TypeError):
            continue
    return pd.NaT


def clean():
    log = {}
    df = pd.read_csv(RAW)
    log["raw_rows"] = len(df)
    log["raw_total_sales_amount"] = round(float(df["sales_amount"].sum()), 2)

    # ---- 1. Profile the raw data (counts BEFORE cleaning) ----
    log["raw_missing_values"] = {c: int(v) for c, v in df.isna().sum().items()}
    log["raw_duplicate_rows"] = int(df.duplicated().sum())
    log["raw_negative_sales_amount"] = int((df["sales_amount"] < 0).sum())
    log["raw_invalid_quantity"] = int((df["quantity"].isna() | (df["quantity"] <= 0)).sum())
    log["raw_invalid_unit_price"] = int((df["unit_price"].isna() | (df["unit_price"] <= 0)).sum())
    region_raw = df["region"]
    log["raw_invalid_region_values"] = int((region_raw.notna() & ~region_raw.isin(VALID_REGIONS)).sum())
    log["raw_unique_region_spellings_invalid"] = sorted(region_raw[region_raw.notna() & ~region_raw.isin(VALID_REGIONS)].unique().tolist())
    parsed_iso = pd.to_datetime(df["order_date"], format="%Y-%m-%d", errors="coerce")
    log["raw_dates_not_iso_format"] = int(parsed_iso.isna().sum())

    # ---- 2. Tidy text columns (remove stray spaces) ----
    for col in ["order_id", "product_name", "category", "region", "state", "customer_id", "order_date"]:
        df[col] = df[col].astype("string").str.strip()
    log["product_names_with_extra_spaces_fixed"] = int((pd.read_csv(RAW)["product_name"] != pd.read_csv(RAW)["product_name"].str.strip()).sum())

    bridge = {"raw_total": log["raw_total_sales_amount"]}   # sales-amount "bridge" raw -> cleaned

    # ---- 3. Remove exact duplicate rows ----
    dup_mask = df.duplicated(keep="first")
    bridge["removed_duplicates"] = round(float(df.loc[dup_mask, "sales_amount"].sum()), 2)
    log["removed_duplicate_rows"] = int(dup_mask.sum())
    df = df[~dup_mask].copy()

    # ---- 4. Missing customer_id: cannot be linked to a customer -> remove ----
    miss_cust = df["customer_id"].isna()
    bridge["removed_missing_customer"] = round(float(df.loc[miss_cust, "sales_amount"].sum()), 2)
    log["removed_missing_customer_rows"] = int(miss_cust.sum())
    df = df[~miss_cust].copy()

    # ---- 5. Fix dates: convert every known format to a real date ----
    df["order_date"] = df["order_date"].apply(parse_date)
    bad_date = df["order_date"].isna()
    bridge["removed_invalid_dates"] = round(float(df.loc[bad_date, "sales_amount"].sum()), 2)
    log["removed_invalid_date_rows"] = int(bad_date.sum())
    df = df[~bad_date].copy()

    # ---- 6. Invalid quantity or unit price -> remove ----
    bad_qp = (df["quantity"] <= 0) | (df["unit_price"] <= 0) | df["quantity"].isna() | df["unit_price"].isna()
    bridge["removed_invalid_qty_or_price"] = round(float(df.loc[bad_qp, "sales_amount"].sum()), 2)
    log["removed_invalid_qty_or_price_rows"] = int(bad_qp.sum())
    df = df[~bad_qp].copy()

    # ---- 7. Region: rebuild from state (fixes missing + misspelt values) ----
    df["region_before"] = df["region"]
    df["region"] = df["state"].map(STATE_TO_REGION)
    log["region_rows_repaired"] = int((df["region_before"] != df["region"]).sum())
    log["rows_with_unknown_state_removed"] = int(df["region"].isna().sum())
    df = df[df["region"].notna()].drop(columns="region_before").copy()

    # ---- 8. Sales amount: recompute as quantity x unit_price ----
    recomputed = (df["quantity"] * df["unit_price"]).round(2)
    wrong = (df["sales_amount"] - recomputed).abs() > 0.01
    log["sales_amount_corrected_rows"] = int(wrong.sum())
    log["sales_amount_corrected_rows_that_were_negative"] = int((wrong & (df["sales_amount"] < 0)).sum())
    raw_remaining = float(df["sales_amount"].sum())
    df["sales_amount"] = recomputed
    bridge["correction_of_wrong_or_negative_amounts"] = round(float(df["sales_amount"].sum()) - raw_remaining, 2)

    # ---- 9. Profit: only where a valid cost exists (never invented) ----
    valid_cost = df["unit_cost"].notna() & (df["unit_cost"] >= 0)
    df["profit"] = (df["sales_amount"] - df["quantity"] * df["unit_cost"]).where(valid_cost).round(2)
    log["rows_without_valid_cost_profit_left_blank"] = int((~valid_cost).sum())

    # ---- 10. New columns for analysis / Power BI ----
    df["order_year"] = df["order_date"].dt.year
    df["order_month"] = df["order_date"].dt.month
    df["month_name"] = df["order_date"].dt.strftime("%b")
    df["year_month"] = df["order_date"].dt.strftime("%Y-%m")
    df["quantity"] = df["quantity"].astype(int)
    products = sorted(df["product_name"].unique())
    df["product_id"] = df["product_name"].map({p: f"P{i + 1:03d}" for i, p in enumerate(products)})

    df = df.sort_values(["order_date", "order_id", "product_name"]).reset_index(drop=True)
    df.insert(0, "line_id", range(1, len(df) + 1))
    df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")
    cols = ["line_id", "order_id", "order_date", "order_year", "order_month", "month_name", "year_month",
            "product_id", "product_name", "category", "quantity", "unit_price", "unit_cost",
            "sales_amount", "profit", "region", "state", "customer_id"]
    df = df[cols]
    df.to_csv(CLEAN, index=False)

    log["cleaned_rows"] = len(df)
    log["cleaned_total_sales_amount"] = round(float(df["sales_amount"].sum()), 2)
    bridge["cleaned_total"] = log["cleaned_total_sales_amount"]
    log["sales_bridge"] = bridge
    LOG.parent.mkdir(exist_ok=True)
    LOG.write_text(json.dumps(log, indent=2))

    # ---- 11. A few ready-made INSERT statements for Oracle (into the staging table) ----
    lines = ["-- Sample INSERTs (first 10 cleaned rows) for the staging table SALES_STG.",
             "-- Use these only to test the table; use the CSV import wizard for all rows.", ""]
    for r in df.head(10).itertuples(index=False):
        vals = [str(r.line_id), f"'{r.order_id}'", f"'{r.order_date}'", str(r.order_year), str(r.order_month),
                f"'{r.month_name}'", f"'{r.year_month}'", f"'{r.product_id}'", "'" + r.product_name.replace("'", "''") + "'",
                f"'{r.category.replace(chr(39), chr(39) * 2)}'", str(r.quantity), str(r.unit_price), str(r.unit_cost),
                str(r.sales_amount), str(r.profit), f"'{r.region}'", f"'{r.state}'", f"'{r.customer_id}'"]
        lines.append("INSERT INTO sales_stg VALUES (" + ", ".join(vals) + ");")
    lines += ["", "COMMIT;", ""]
    (ROOT / "sql" / "sample_inserts.sql").write_text("\n".join(lines))
    return df, log


if __name__ == "__main__":
    df, log = clean()
    print(f"Raw rows: {log['raw_rows']:,}  ->  cleaned rows: {log['cleaned_rows']:,}")
    print(f"Raw total sales_amount    : {log['raw_total_sales_amount']:,.2f}")
    print(f"Cleaned total sales_amount: {log['cleaned_total_sales_amount']:,.2f}")
    print("Saved:", CLEAN)
