# Power BI DAX Measures & Calendar Model

Semantic model tables:
- **`RetailSales`** — imported from `data/retail_customer_sales_cleaned.csv` (`7,000` transactions)
- **`DimDate`** — calculated calendar table spanning `2023-01-01` through `2024-12-31`

Organize all measures inside a dedicated display folder or `_Measures` table for a clean field pane.

## 1. Calendar Table (`Modeling > New table`)
```DAX
DimDate =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2023, 1, 1 ), DATE ( 2024, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & QUARTER ( [Date] ),
    "Month No", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMM" ),
    "Year-Month", FORMAT ( [Date], "YYYY-MM" )
)
```
Configure sorting and relationships:
1. Select `DimDate[Month]` -> **Column tools > Sort by column** -> `Month No`.
2. In **Model view**, link `RetailSales[order_date]` (Many) -> `DimDate[Date]` (One), single cross-filter direction.
3. Build hierarchy `Date Hierarchy`: `Year` -> `Quarter` -> `Month`.

## 2. Executive KPI Measures
```DAX
Net Revenue = SUM ( RetailSales[sales_amount] )

Gross Revenue = SUM ( RetailSales[gross_amount] )

Total Profit = SUM ( RetailSales[profit_amount] )

Profit Margin % = DIVIDE ( [Total Profit], [Net Revenue] )

Total Orders = DISTINCTCOUNT ( RetailSales[transaction_id] )

Total Units Sold = SUM ( RetailSales[quantity] )

Average Order Value = DIVIDE ( [Net Revenue], [Total Orders] )

Unique Customers = DISTINCTCOUNT ( RetailSales[customer_id] )
```

## 3. Customer, Discount & Operations Measures
```DAX
Total Discount Given = SUM ( RetailSales[discount_amount] )

Avg Discount % = AVERAGE ( RetailSales[discount_rate] )

Returned Orders = SUM ( RetailSales[is_returned] )

Return Rate % = DIVIDE ( [Returned Orders], [Total Orders] )

Avg Delivery Days = AVERAGE ( RetailSales[delivery_days] )

Avg Customer Rating = AVERAGE ( RetailSales[customer_rating] )
```

## 4. Time Intelligence & Ranking Measures
```DAX
Revenue Prior Month =
CALCULATE ( [Net Revenue], DATEADD ( DimDate[Date], -1, MONTH ) )

Revenue MoM % =
DIVIDE ( [Net Revenue] - [Revenue Prior Month], [Revenue Prior Month] )

Revenue Prior Year =
CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( DimDate[Date] ) )

Revenue YoY % =
DIVIDE ( [Net Revenue] - [Revenue Prior Year], [Revenue Prior Year] )

Cumulative Revenue =
CALCULATE (
    [Net Revenue],
    FILTER ( ALLSELECTED ( DimDate[Date] ), DimDate[Date] <= MAX ( DimDate[Date] ) )
)

Revenue Share % =
DIVIDE ( [Net Revenue], CALCULATE ( [Net Revenue], ALLSELECTED ( RetailSales ) ) )

Product Revenue Rank =
RANKX ( ALLSELECTED ( RetailSales[product_name] ), [Net Revenue], , DESC, DENSE )
```

> Note: `Revenue MoM %` and `Revenue YoY %` evaluate to blank in the initial period where no historical baseline exists in the dataset.
