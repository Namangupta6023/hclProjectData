# Power BI Dashboard Build Specification

This guide provides the exact data-prep steps, semantic model configuration, layout grid (`1280 x 720`), visual mappings, and reconciliation benchmarks to assemble the interactive dashboard in **Power BI Desktop**.

## 1. Power Query Ingestion (`Get Data > Text/CSV`)
1. Import `data/retail_customer_sales_cleaned.csv` and open **Transform Data**.
2. Rename the query to `RetailSales`.
3. Verify column data types:
   - **Date:** `order_date`, `delivery_date`
   - **Whole Number:** `delivery_days`, `order_year`, `order_month`, `age`, `quantity`, `customer_rating`, `is_returned`
   - **Decimal / Fixed Decimal:** `income`, `unit_price`, `gross_amount`, `discount_rate`, `discount_amount`, `sales_amount`, `cost_amount`, `profit_amount`, `profit_margin_pct`
   - **Text:** all ID, category, geography, demographic, payment, and status fields.
4. *(Optional for Filled Map)* **Add Column > Custom Column** -> `country = "India"`.
5. Click **Close & Apply**.

## 2. Data Model & Hierarchies
1. Create `DimDate` and all DAX measures from `powerbi/dax_measures.md`.
2. Set **Data Category** (`Column tools`): `state` -> *State or Province*, `city` -> *City*, `country` -> *Country/Region*.
3. Create drill-down hierarchies on `RetailSales`:
   - `Category Hierarchy`: `product_category` -> `product_name`
   - `Geography Hierarchy`: `region` -> `state` -> `city`

## 3. Theme & Canvas Layout (`16:9`, `1280 x 720`)
1. Apply `powerbi/theme.json` via **View > Themes > Browse for themes**.
2. Set canvas background to `#0F172A` with 0% transparency.

| Zone | Visual | X | Y | W | H | Fields / Measures |
|---|---|---:|---:|---:|---:|---|
| Header | Title Text Box | 20 | 10 | 560 | 45 | **RETAIL SALES & CUSTOMER ANALYTICS** |
| S1 | Date Slicer (Between) | 595 | 12 | 250 | 45 | `DimDate[Date]` |
| S2 | Region Slicer (Dropdown) | 855 | 12 | 190 | 45 | `RetailSales[region]` |
| S3 | Segment Slicer (Dropdown) | 1055 | 12 | 205 | 45 | `RetailSales[customer_segment]` |
| K1-K6 | Six KPI Cards | 20..1060 | 68 | 198 | 78 | `Net Revenue`, `Total Profit`, `Profit Margin %`, `Total Orders`, `Average Order Value`, `Return Rate %` |
| V1 | Line & Area Chart | 20 | 158 | 610 | 265 | X: `DimDate[Date Hierarchy]`, Y: `Net Revenue`, `Total Profit` |
| V2 | Clustered Bar Chart | 645 | 158 | 305 | 265 | Axis: `Geography Hierarchy`, Values: `Net Revenue` |
| V3 | Donut Chart | 965 | 158 | 295 | 265 | Legend: `Category Hierarchy`, Values: `Net Revenue` |
| V4 | Horizontal Bar (Top 10) | 20 | 438 | 410 | 265 | Y: `product_name` (Top N = 10), X: `Net Revenue` |
| V5 | Treemap / Map | 445 | 438 | 395 | 265 | Group: `state`, Values: `Net Revenue` |
| V6 | Clustered Column | 855 | 438 | 405 | 265 | Axis: `payment_method` (or `customer_segment`), Values: `Net Revenue`, Tooltips: `Return Rate %`, `Avg Customer Rating` |

## 4. Recommended Second Page ("Customer & Operations Deep Dive")
Add a second report tab with:
- Slicers for `product_category`, `delivery_mode`, `gender`
- Card: `Unique Customers` (`1,576`), `Avg Delivery Days` (`5.65`), `Avg Customer Rating` (`3.09`)
- Matrix: `age_group` x `income_bracket` showing `Net Revenue`, `Total Orders`, and `Avg Discount %`
- Bar chart: `Return Rate %` by `product_category` and `delivery_mode`

## 5. Reconciliation Benchmarks (Unfiltered)
Verify these exact totals against `reports/test_report.md` (within +/- 0.1%):

| Metric | Expected Benchmark |
|---|---:|
| Net Revenue | 76,731,189.27 |
| Total Profit | 25,127,882.66 |
| Profit Margin % | 32.75% |
| Total Orders | 7,000 |
| Total Units Sold | 21,068 |
| Average Order Value | 10,961.60 |
| Unique Customers | 1,576 |
| Return Rate % | 12.57% |
| Avg Delivery Days | 5.65 |
| Avg Customer Rating | 3.09 |

- **Regional Revenue:** East `20,018,192.35` | West `19,758,995.56` | South `18,890,109.55` | North `18,063,891.81`
- **Top Product:** LED Monitor (`7,859,851.28`)
- **Top Category:** Electronics (`37,639,557.39`)
