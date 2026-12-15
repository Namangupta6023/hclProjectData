# Business Insights & Executive Summary

All metrics below are computed programmatically from `data/retail_customer_sales_cleaned.csv` covering **7,000 deduplicated retail transactions** between **January 2023 and December 2024** (currency: INR).

## 1. Headline Performance Indicators
| Metric | Value |
|---|---|
| Net Revenue | INR 76,731,189.27 |
| Gross Merchandise Value (before discount) | INR 95,643,992.57 |
| Total Discounts Granted | INR 18,912,803.30 (avg 19.99%) |
| Total Net Profit | INR 25,127,882.66 (32.75% margin) |
| Total Transactions | 7,000 |
| Total Units Sold | 21,068 |
| Average Order Value (AOV) | INR 10,961.60 |
| Unique Customers | 1,576 (94.5% repeat buyers) |
| Return Rate | 12.57% (880 returned orders) |
| Average Delivery Lead Time | 5.65 days |
| Average Customer Rating | 3.09 / 5.00 |

## 2. Revenue Drivers by Product & Category
- **Electronics** (49.1% of revenue) and **Furniture** (34.0%) together account for **83.0%** of total revenue despite lower unit counts than Grocery and Clothing.
- Top-grossing SKU is **LED Monitor** (INR 7,859,851.28), and the top 3 SKUs contribute **30.1%** of revenue.

| Category | Revenue (INR) | Share | Profit (INR) | Margin | Return Rate |
|---|---|---|---|---|---|
| Electronics | 37,639,557.39 | 49.1% | 12,352,219.50 | 32.82% | 12.10% |
| Furniture | 26,057,893.88 | 34.0% | 8,547,604.77 | 32.80% | 13.18% |
| Clothing | 7,781,680.39 | 10.1% | 2,521,027.84 | 32.40% | 13.50% |
| Grocery | 2,685,875.10 | 3.5% | 874,840.19 | 32.57% | 12.46% |
| Office Supplies | 2,566,182.51 | 3.3% | 832,190.36 | 32.43% | 11.49% |

| Rank | Product | Category | Units Sold | Revenue (INR) |
|---|---|---|---|---|
| 1 | LED Monitor | Electronics | 1,204 | 7,859,851.28 |
| 2 | Wireless Mouse | Electronics | 1,223 | 7,742,278.92 |
| 3 | USB-C Hub | Electronics | 1,220 | 7,523,589.74 |
| 4 | Laptop Stand | Electronics | 1,154 | 7,347,640.69 |
| 5 | Bluetooth Speaker | Electronics | 1,173 | 7,166,196.76 |
| 6 | Filing Cabinet | Furniture | 650 | 5,880,199.69 |
| 7 | Study Table | Furniture | 567 | 5,493,977.41 |
| 8 | Bean Bag | Furniture | 612 | 5,479,646.08 |
| 9 | Office Chair | Furniture | 613 | 4,941,685.01 |
| 10 | Bookshelf | Furniture | 519 | 4,262,385.69 |

## 3. Geographic & Temporal Performance
- **Top Region:** **East** leads with INR 20,018,192.35 (26.1% share), followed closely by **West** (25.8%). All four regions remain balanced between 23.5% and 26.1% of sales.
- **Top State:** **Maharashtra** (INR 5,769,832.79).
- **Temporal Trend:** Peak month was **2024-10** (INR 3,857,735.51, 314 orders), while the lowest month was **2024-06** (INR 2,322,091.44). Year-over-year revenue moved **-1.50%** from 2023 to 2024.

| Region | Orders | Revenue (INR) | Share | Profit (INR) |
|---|---|---|---|---|
| East | 1,765 | 20,018,192.35 | 26.1% | 6,607,664.00 |
| West | 1,798 | 19,758,995.56 | 25.8% | 6,472,920.07 |
| South | 1,761 | 18,890,109.55 | 24.6% | 6,177,763.05 |
| North | 1,676 | 18,063,891.81 | 23.5% | 5,869,535.54 |

## 4. Customer Segments, Payment Mix & Operations
- **Customer Segments:** **Consumer** drives 54.4% of revenue, **Corporate** contributes 30.7%, and **Home Office** accounts for 14.9%.
- **Delivery Lead Times:** Average delivery duration across modes is tightly clustered: Express (5.63 days), Standard (5.65 days), Same-Day (5.77 days). Expedited tiers (`Same-Day` and `Express`) currently exhibit nearly identical transit times to `Standard`, signaling an operational SLA gap.
- **Product Returns:** Overall return rate is **12.57%**, peaking in **Clothing** (13.50%) and lowest in **Office Supplies** (11.49%).

## 5. Strategic Recommendations
1. **Audit Expedited Delivery SLAs:** Align carrier dispatch workflows so `Same-Day` and `Express` orders fulfill measurably faster than `Standard` shipping.
2. **Protect High-Margin Electronics & Furniture Stock:** Over 83% of revenue originates from these two categories; safeguard vendor inventory and bundle accessories (e.g., USB-C Hub + Laptop Stand).
3. **Investigate Clothing Returns:** Analyze sizing/quality feedback on Clothing SKUs to bring its 13.5% return rate closer to the catalog baseline.
4. **Target Corporate & Home Office Retention:** With high per-order spend in B2B/remote-work segments, introduce tiered volume discounts rather than flat 20% average discounting.
5. **Lift Customer Satisfaction Scores:** An average rating of 3.09 / 5.00 leaves clear headroom to convert `Medium` satisfaction buyers into repeat advocates.
