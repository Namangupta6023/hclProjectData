# DAX Measures

Table names used below: **`Sales`** (imported from `data/cleaned_sales.csv`) and **`DimDate`** (calendar table created in DAX).
Create each item with **Modeling > New measure** (or **New table** for DimDate). Put all measures in a table called `_Measures` (optional, keeps the field list tidy).

## 1. Calendar table (Modeling > New table)
```DAX
DimDate =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2024, 1, 1 ), DATE ( 2025, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & QUARTER ( [Date] ),
    "Month No", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMM" ),
    "Year-Month", FORMAT ( [Date], "YYYY-MM" )
)
```
Then: select column **Month** > *Column tools* > **Sort by column** > `Month No`.
Relationship (Model view): `Sales[order_date]` (many) -> `DimDate[Date]` (one), single direction. `Sales[order_date]` must have data type **Date**.
Create a hierarchy `Date Hierarchy` = Year > Quarter > Month for drill-down.

## 2. KPI measures (the 5 required cards)
```DAX
Total Revenue       = SUM ( Sales[sales_amount] )
Total Orders        = DISTINCTCOUNT ( Sales[order_id] )
Total Quantity Sold = SUM ( Sales[quantity] )
Average Order Value = DIVIDE ( [Total Revenue], [Total Orders] )
Total Customers     = DISTINCTCOUNT ( Sales[customer_id] )
```
Format: Revenue and AOV as currency / `#,0`; counts as whole numbers.

## 3. Supporting measures
```DAX
Order Lines     = COUNTROWS ( Sales )
Total Profit    = SUM ( Sales[profit] )           -- available only because this dataset has a cost column
Profit Margin % = DIVIDE ( [Total Profit], [Total Revenue] )

Revenue Previous Month =
CALCULATE ( [Total Revenue], DATEADD ( DimDate[Date], -1, MONTH ) )

Revenue MoM % =
DIVIDE ( [Total Revenue] - [Revenue Previous Month], [Revenue Previous Month] )

Revenue Last Year =
CALCULATE ( [Total Revenue], SAMEPERIODLASTYEAR ( DimDate[Date] ) )

Revenue YoY % =
DIVIDE ( [Total Revenue] - [Revenue Last Year], [Revenue Last Year] )

Running Total Revenue =
CALCULATE (
    [Total Revenue],
    FILTER ( ALLSELECTED ( DimDate[Date] ), DimDate[Date] <= MAX ( DimDate[Date] ) )
)

Revenue % of Total =
DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALLSELECTED ( Sales ) ) )

Product Rank =
RANKX ( ALLSELECTED ( Sales[product_name] ), [Total Revenue], , DESC, DENSE )
```
Notes: YoY and MoM show blank for the first year / month because there is no earlier period in the data - this is correct, not an error.

## 4. Reconciliation helper (optional, put on a hidden page)
```DAX
Rows Loaded = COUNTROWS ( Sales )
```
Compare with the CSV row count and the values in `reports/test_report.md`.
