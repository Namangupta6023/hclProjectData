# Oracle SQL Developer Import Guide

Target environment: **Oracle Database 12c+** (uses `FETCH FIRST N ROWS ONLY`) and **Oracle SQL Developer**.

## Step 1 — Create Staging and Star-Schema Tables
1. Connect to your target schema in SQL Developer.
2. Open `sql/create_tables.sql`.
3. Select **Sections 0 through 4** (everything above Section 5) and run as a script (**F5**).
4. Verify that `RETAIL_SALES_STG`, `DIM_PRODUCT`, `DIM_CUSTOMER`, and `RETAIL_SALES` are created without errors.

## Step 2 — Import Cleaned Data into `RETAIL_SALES_STG`
1. In the **Connections** navigator, expand your connection -> **Tables** -> refresh if needed.
2. Right-click `RETAIL_SALES_STG` -> **Import Data...**
3. Select `data/retail_customer_sales_cleaned.csv`.
4. Set Format = `csv`, check **Header**, Delimiter = `,`, Quote = `"`. Verify all **37 columns** appear cleanly in the preview.
5. Choose Import Method = **Insert**, confirm column mapping aligns by name across all 37 fields, and click **Finish**.

> **Quick smoke test alternative:** To verify DDL constraints on 10 rows without running the wizard, execute `sql/sample_inserts.sql` instead.

## Step 3 — Load Star Schema & Verify Row Counts
1. Run **Section 5 and Section 6** of `sql/create_tables.sql` (select those statements and press **F5**).
2. Confirm the post-load checks report:
   - `retail_sales_stg`: `7,000`
   - `retail_sales`: `7,000`
   - `dim_product`: `25`
   - `dim_customer`: `1,576`

## Step 4 — Execute Analytical Queries & Reconcile Totals
Open `sql/sales_analysis_queries.sql`, execute each query (`Ctrl+Enter`), and record the Oracle totals in `reports/test_report.md` to verify agreement within 0.1% of the Python baseline (`76,731,189.27` net revenue; `7,000` orders).

## Troubleshooting
| Symptom | Cause & Resolution |
|---|---|
| `ORA-01722: invalid number` during import | **Header** checkbox was left unchecked in the wizard; enable it and retry. |
| `ORA-02291: integrity constraint violated` | `DIM_PRODUCT` or `DIM_CUSTOMER` was not loaded before `RETAIL_SALES`; run Section 5 statements in order. |
| `ORA-00933` on `FETCH FIRST` | Database version is Oracle 11g or earlier; wrap the sorted query and filter with `WHERE ROWNUM <= 10`. |
