# Power BI Dashboard Construction Guide

**Status:** no `.pbix` file is included. Power BI Desktop is not available in the build environment, so the dashboard has to be
built by you with the exact steps below (about 30-40 minutes). The cleaned data, DAX, theme and layout are ready.

Power BI Desktop is Windows-only and free. Check your numbers against the **expected values** in section 8 when finished.

## 1. Load the data
1. Open Power BI Desktop > **Get data > Text/CSV** > choose `data/cleaned_sales.csv` > **Transform Data**.
2. In Power Query set data types: `order_date` = **Date**; `quantity`, `line_id`, `order_year`, `order_month` = **Whole number**; `unit_price`, `unit_cost`, `sales_amount`, `profit` = **Fixed decimal number**; the rest = **Text**.
3. (For the map) **Add Column > Custom Column**, name `country`, formula `"India"`. Then **Close & Apply**.
4. Rename the query to `Sales`.

## 2. Model
- Create `DimDate` and the relationship exactly as in `dax_measures.md` (section 1).
- Create the measures from `dax_measures.md` (sections 2 and 3).
- Column tools: set `state` > Data category **State or Province**; `country` > **Country/Region**.
- Create hierarchies: `Category > Product` (from `category`, `product_name`) and `Region > State` (from `region`, `state`).

## 3. Apply the theme and page setup
1. **View > Themes > Browse for themes** > select `powerbi/theme.json`. (If Power BI shows an error, skip the file and set colors manually: page background `#0B1426`, visual background `#111C33`, accents `#1F6FEB` and `#14B8A6`, text `#E6EDF7`.)
2. **Format page**: Canvas settings = 16:9 (1280 x 720); Canvas background `#0B1426`.

## 4. Layout (canvas 1280 x 720; set Position/Size in *Format > General > Properties*)
| # | Element | X | Y | W | H |
|---|---|---|---|---|---|
| 0 | Title text box: **SALES PERFORMANCE ANALYTICS** (Segoe UI Semibold 24, white; teal underline shape optional) | 20 | 10 | 700 | 50 |
| S1 | Slicer - Date (Between) | 20 | 65 | 300 | 55 |
| S2 | Slicer - Region (Dropdown) | 335 | 65 | 200 | 55 |
| S3 | Slicer - Category (Dropdown) | 550 | 65 | 250 | 55 |
| K1-K5 | Five KPI cards | 20, 270, 520, 770, 1020 | 130 | 240 | 85 |
| C1 | Monthly revenue line chart | 20 | 225 | 600 | 235 |
| C2 | Regional bar chart | 630 | 225 | 300 | 235 |
| C3 | Category donut | 940 | 225 | 320 | 235 |
| C4 | Top 10 products (horizontal bar) | 20 | 470 | 420 | 240 |
| C5 | Map / treemap by state | 450 | 470 | 400 | 240 |
| C6 | Orders vs revenue combo chart | 860 | 470 | 400 | 240 |

## 5. Field mappings
| Visual | Type | Fields |
|---|---|---|
| K1 Total Revenue | Card | `Total Revenue` |
| K2 Total Orders | Card | `Total Orders` |
| K3 Total Quantity Sold | Card | `Total Quantity Sold` |
| K4 Average Order Value | Card | `Average Order Value` |
| K5 Total Customers | Card | `Total Customers` |
| C1 Monthly Revenue Trend | Line chart | X-axis: `DimDate[Date Hierarchy]` (Year > Quarter > Month) or `DimDate[Year-Month]`; Y-axis: `Total Revenue` |
| C2 Regional Sales | Clustered column / bar | Axis: `Region > State` hierarchy; Values: `Total Revenue` |
| C3 Category Sales | Donut | Legend: `Category > Product` hierarchy; Values: `Total Revenue`; Detail labels: percentage |
| C4 Top 10 Products | Clustered bar (horizontal) | Y-axis: `Sales[product_name]`; X-axis: `Total Revenue`. Filter pane > visual filter on `product_name` > **Top N** = 10 by `Total Revenue` |
| C5 Sales Distribution | Filled map (needs internet for Bing Maps) | Location: `Sales[state]` (+ `country` for accuracy); Bubble/fill value: `Total Revenue`. **Alternative if maps are disabled: Treemap** with Group = `state`, Values = `Total Revenue` |
| C6 Order & Revenue Analysis | Line and clustered column | Shared axis: `DimDate[Year-Month]`; Column y: `Total Orders`; Line y: `Total Revenue` |
| S1 | Slicer | `DimDate[Date]` (style: Between) |
| S2 | Slicer | `Sales[region]` (style: Dropdown) |
| S3 | Slicer | `Sales[category]` (style: Dropdown) |

## 6. Interactivity and drill-down
- Cross-filtering works by default; check with **Format > Edit interactions** that slicers affect all visuals.
- **Drill-down:** on C1, C2 and C3 turn on the drill-down arrow (top-right of the visual) and use *Drill down* to move Year > Quarter > Month, Region > State, Category > Product.
- Optional: **Insert > Buttons > Reset** with a bookmark of the default state to clear all slicers.

## 7. Formatting checklist
- All visuals: background `#111C33`, border `#22304D` radius 8, title 12 pt white, no gridlines or light gridlines, 10 px gaps.
- Cards: callout value 26 pt, category label 11 pt `#C9D6EA`; accent a thin teal bar on the left of each card.
- Use blue `#1F6FEB` for revenue and teal `#14B8A6` for orders/secondary series.
- Add data labels only on C2, C3 and C4; keep other visuals uncluttered.
- Save as `powerbi/Sales_Performance_Dashboard.pbix`, then take a screenshot (Windows + Shift + S) into `screenshots/`.

## 8. Expected values (reconcile your dashboard against these; tolerance 0.1%)
With **no slicers applied**:

| KPI | Expected |
|---|---|
| Total Revenue | 16,290,573.29 |
| Total Orders | 3,556 |
| Total Quantity Sold | 8,996 |
| Average Order Value | 4,581.15 |
| Total Customers | 886 |
| Rows (order lines) | 4,936 |

Region revenue: South 5,231,226; North 4,209,038; West 3,705,398; East 2,425,545; Central 719,366.
Top product: Wireless Earbuds (1,342,505).
Record your values in the cross-validation table in `reports/test_report.md`.
