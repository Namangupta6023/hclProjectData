# Importing the cleaned CSV into Oracle (SQL Developer)

You need: Oracle Database (11g/12c/19c/21c/XE) and **Oracle SQL Developer**. The scripts use `FETCH FIRST`, so use Oracle **12c or newer** for the queries.

## Step 1 - Create the tables
1. Open SQL Developer and connect to your database (the schema you connect with will own the tables).
2. `File > Open` and choose `sql/create_tables.sql`.
3. Select **only sections 0 to 3** (everything above "4. Move data from staging") and click **Run Script** (F5 icon).
   Section 4 and 5 are run later. You should see `Table SALES_STG created`, `DIM_PRODUCT created`, `SALES created`.

## Step 2 - Import `data/cleaned_sales.csv` into `SALES_STG`
1. In the **Connections** panel expand your connection > **Tables**. Press the refresh icon if `SALES_STG` is not visible.
2. Right-click **SALES_STG** > **Import Data...**
3. Choose `data/cleaned_sales.csv` > **Next**.
4. Format = **csv**, tick **Header**, delimiter `,`, leave quote as `"`. The preview must show 18 columns (`line_id` ... `customer_id`). **Next**.
5. Import Method = **Insert**. **Next**.
6. Column mapping: should say *Name* matches automatically for all 18 columns (the order is the same as the table). **Next** > **Finish**.
7. Wait for "Import Data finished".

## Step 3 - Check the staging load
```sql
SELECT COUNT(*) FROM sales_stg;            -- must equal the number of data rows in the CSV
SELECT SUM(sales_amount) FROM sales_stg;   -- compare with reports/test_report.md
```
The CSV has one header line, so rows = (line count of the file) - 1. The expected numbers are in `reports/test_report.md`.

## Step 4 - Fill the final tables
Run **sections 4 and 5** of `create_tables.sql` (select them and press F5). This loads `DIM_PRODUCT`, converts the text dates with `TO_DATE`, loads `SALES` and prints row counts.
If a constraint fails (for example a CHECK constraint), the error names it - it means the CSV is not the cleaned file.

## Step 5 - Run the analysis
Open `sql/sales_analysis_queries.sql`, run each query with **Ctrl+Enter**, and record the totals (Q1, Q2, Q7, Q14) in the cross-validation table in `reports/test_report.md`. They must agree with the Python values within 0.1%.

## Alternative (tiny test only)
`sql/sample_inserts.sql` holds 10 ready-made `INSERT` statements for `SALES_STG` (the first 10 cleaned rows). Useful to test the table definition; use the import wizard for the full file.

## Common problems
| Problem | Fix |
|---|---|
| `ORA-00942 table or view does not exist` | You are connected to a different schema, or section 1-3 did not run. |
| Import wizard shows 1 column | Delimiter is wrong - choose comma. |
| `ORA-01722 invalid number` | Header row was imported as data - tick **Header**. |
| `ORA-02291 integrity constraint` | Run the `dim_product` INSERT before the `sales` INSERT. |
| `ORA-00933 ... FETCH FIRST` | Oracle older than 12c. Replace with `WHERE ROWNUM <= 10` on a sorted subquery. |
