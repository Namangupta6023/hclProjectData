# Business Insights Report

> **Data note:** the dataset is **synthetic (computer-generated sample data)**, not real business data. These
> insights show *how* to read the dashboard; they do not describe a real company. Every number below is
> calculated from `data/cleaned_sales.csv` by `python/analysis.py`. Currency is INR (Rs.).

## 1. Headline KPIs
| KPI | Value |
|---|---|
| Total revenue | Rs. 16,290,573 |
| Total orders | 3,556 |
| Total quantity sold | 8,996 units |
| Average order value | Rs. 4,581 |
| Total customers | 886 |
| Total profit (synthetic cost field) | Rs. 6,523,743 (40.0% margin) |

## 2. Which products generate the most revenue?
The best product is **Wireless Earbuds** with Rs. 1,342,505 (8.2% of revenue).
The top 3 products (Wireless Earbuds, Smartphone, Running Shoes) together contribute 23.7% of revenue.

| Rank | Product | Revenue (Rs.) |
|---|---|---|
| 1 | Wireless Earbuds | 1,342,505 |
| 2 | Smartphone | 1,335,972 |
| 3 | Running Shoes | 1,186,331 |
| 4 | Air Fryer | 1,107,000 |
| 5 | Cookware Set | 1,025,704 |
| 6 | Bluetooth Speaker | 1,015,805 |
| 7 | Smart Watch | 906,634 |
| 8 | Mixer Grinder | 852,496 |
| 9 | Denim Jeans | 773,077 |
| 10 | Dumbbell Set | 754,151 |

## 3. Which region performs best?
**South** is the top region with Rs. 5,231,226 (32.1% of revenue); the weakest is
**Central** with Rs. 719,366 (4.4%). The best region earns 7.3x the weakest.
At state level the leader is **Maharashtra** (Rs. 2,087,163).

| Region | Revenue (Rs.) | Share |
|---|---|---|
| South | 5,231,226 | 32.1% |
| North | 4,209,038 | 25.8% |
| West | 3,705,398 | 22.7% |
| East | 2,425,545 | 14.9% |
| Central | 719,366 | 4.4% |

## 4. Which month has the highest sales?
The highest month is **2025-11** (Rs. 1,057,855, 237 orders);
the lowest is **2024-03** (Rs. 444,518).
October-December produce 34.7% of all revenue, and 2025 revenue is +17.9% versus 2024.

## 5. Which categories contribute most?
| Category | Revenue (Rs.) | Share | Profit margin |
|---|---|---|---|
| Electronics | 4,957,114 | 30.4% | 32.1% |
| Home & Kitchen | 3,776,915 | 23.2% | 38.3% |
| Clothing | 3,287,639 | 20.2% | 46.8% |
| Sports | 2,004,699 | 12.3% | 41.3% |
| Beauty | 1,463,082 | 9.0% | 51.1% |
| Books & Stationery | 801,124 | 4.9% | 46.4% |

**Electronics** is the largest category. **Beauty** has the highest margin (51.1%)
and **Electronics** the lowest (32.1%). (Margins use the cost field of the synthetic dataset.)

## 6. Patterns management can observe
- Revenue is seasonal: the festive quarter (Oct-Dec) carries 34.7% of annual sales.
- Sales are concentrated: top 3 products = 23.7% of revenue; top region = 32.1%.
- 91.6% of customers placed more than one order; the rest bought once.
- Average order value is Rs. 4,581; order count and revenue move together month to month (see chart 05).

## 7. Recommendations (based on the numbers above)
1. **Stock and promote for Q4.** Plan inventory and ad budget before October because that quarter carries 34.7% of revenue.
2. **Protect the best sellers.** Keep Wireless Earbuds and the other top-3 products in stock; check supplier risk because of the 23.7% concentration.
3. **Grow the weakest region.** Central generates only 4.4% of revenue - test local offers or delivery improvements there.
4. **Review Electronics.** It has the lowest margin; review pricing or supplier cost.
5. **Improve repeat purchases.** With 91.6% repeat customers, loyalty offers or email follow-ups could raise lifetime value.
6. **Raise average order value** with bundles (e.g. accessories with top products) since AOV is Rs. 4,581.

## 8. Limitations
Synthetic data, one currency, no returns table, no marketing-spend data. Findings must be re-run on real data before being used for decisions.
