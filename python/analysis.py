"""
analysis.py
-----------
Step 2 of the pipeline.  Reads data/cleaned_sales.csv and produces:
    reports/charts/*.png        (7 charts)
    reports/kpis.json           (headline numbers used later for validation)
    reports/business_insights.md (insights written from the REAL calculated numbers)

Run from the project root:   python python/analysis.py
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")                     # draw charts to files, no pop-up window
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "reports" / "charts"
CHARTS.mkdir(parents=True, exist_ok=True)
sns.set_theme(style="whitegrid")
BLUE, TEAL = "#1F6FEB", "#14B8A6"
fmt = lambda x: f"{x:,.0f}"               # number formatting helper (e.g. 1,234,567)

df = pd.read_csv(ROOT / "data" / "cleaned_sales.csv", parse_dates=["order_date"])

# ---------------- KPIs ----------------
revenue = df["sales_amount"].sum()
orders = df["order_id"].nunique()
qty = int(df["quantity"].sum())
customers = df["customer_id"].nunique()
profit = df["profit"].sum()
kpis = dict(total_revenue=round(revenue, 2), total_orders=int(orders), total_quantity=qty,
            average_order_value=round(revenue / orders, 2), total_customers=int(customers),
            total_profit=round(profit, 2), profit_margin_pct=round(profit / revenue * 100, 2),
            order_lines=len(df))

monthly = df.groupby("year_month").agg(revenue=("sales_amount", "sum"), orders=("order_id", "nunique")).reset_index()
region = df.groupby("region")["sales_amount"].sum().sort_values(ascending=False)
state = df.groupby("state")["sales_amount"].sum().sort_values(ascending=False)
category = df.groupby("category").agg(revenue=("sales_amount", "sum"), profit=("profit", "sum")).sort_values("revenue", ascending=False)
category["margin_pct"] = category["profit"] / category["revenue"] * 100
top_products = df.groupby("product_name")["sales_amount"].sum().sort_values(ascending=False).head(10)
yearly = df.groupby("order_year")["sales_amount"].sum()

kpis["monthly_revenue"] = {k: round(v, 2) for k, v in zip(monthly["year_month"], monthly["revenue"])}
kpis["region_revenue"] = {k: round(v, 2) for k, v in region.items()}
kpis["category_revenue"] = {k: round(v, 2) for k, v in category["revenue"].items()}
kpis["top10_products"] = {k: round(v, 2) for k, v in top_products.items()}
(ROOT / "reports" / "kpis.json").write_text(json.dumps(kpis, indent=2))

# ---------------- charts ----------------
def save(name):
    plt.tight_layout(); plt.savefig(CHARTS / name, dpi=150); plt.close()

plt.figure(figsize=(11, 5))                                   # 1 monthly trend
plt.plot(monthly["year_month"], monthly["revenue"], marker="o", color=BLUE, linewidth=2)
plt.title("Monthly Revenue Trend (INR) - synthetic data"); plt.xlabel("Month"); plt.ylabel("Revenue (INR)")
plt.xticks(rotation=60); plt.gca().yaxis.set_major_formatter(lambda x, p: fmt(x)); save("01_monthly_revenue_trend.png")

plt.figure(figsize=(8, 5))                                    # 2 region
sns.barplot(x=region.index, y=region.values, color=BLUE)
plt.title("Regional Sales Comparison"); plt.xlabel("Region"); plt.ylabel("Revenue (INR)")
plt.gca().yaxis.set_major_formatter(lambda x, p: fmt(x)); save("02_region_sales.png")

plt.figure(figsize=(9, 5.5))                                  # 3 top 10 products
sns.barplot(x=top_products.values, y=top_products.index, color=TEAL)
plt.title("Top 10 Products by Revenue"); plt.xlabel("Revenue (INR)"); plt.ylabel("Product")
plt.gca().xaxis.set_major_formatter(lambda x, p: fmt(x)); save("03_top10_products.png")

plt.figure(figsize=(7, 7))                                    # 4 category donut
plt.pie(category["revenue"], labels=category.index, autopct="%1.1f%%", startangle=90,
        wedgeprops=dict(width=0.45), colors=sns.color_palette("crest", len(category)))
plt.title("Category-wise Sales Share"); save("04_category_donut.png")

fig, ax1 = plt.subplots(figsize=(11, 5))                      # 5 orders vs revenue
ax1.bar(monthly["year_month"], monthly["orders"], color=TEAL, alpha=0.8)
ax1.set_xlabel("Month"); ax1.set_ylabel("Number of orders", color=TEAL); ax1.tick_params(axis="x", rotation=60)
ax2 = ax1.twinx(); ax2.plot(monthly["year_month"], monthly["revenue"], color=BLUE, marker="o")
ax2.set_ylabel("Revenue (INR)", color=BLUE); ax2.grid(False)
ax2.yaxis.set_major_formatter(lambda x, p: fmt(x)); plt.title("Orders vs Revenue by Month"); save("05_orders_vs_revenue.png")

plt.figure(figsize=(9, 6))                                    # 6 state sales (map alternative)
sns.barplot(x=state.values, y=state.index, color=BLUE)
plt.title("Sales Distribution by State (map alternative)"); plt.xlabel("Revenue (INR)"); plt.ylabel("State")
plt.gca().xaxis.set_major_formatter(lambda x, p: fmt(x)); save("06_state_sales.png")

pivot = df.pivot_table(index="region", columns="category", values="sales_amount", aggfunc="sum")
plt.figure(figsize=(10, 5))                                   # 7 region x category heatmap
sns.heatmap(pivot, annot=True, fmt=",.0f", cmap="Blues", cbar=False)
plt.title("Revenue by Region and Category (INR)"); save("07_region_category_heatmap.png")

# ---------------- insights (all numbers come from the data above) ----------------
best_month = monthly.loc[monthly["revenue"].idxmax()]
worst_month = monthly.loc[monthly["revenue"].idxmin()]
q4_share = df[df["order_month"] >= 10]["sales_amount"].sum() / revenue * 100
growth = (yearly[2025] / yearly[2024] - 1) * 100
share = lambda s: s / revenue * 100
orders_per_cust = df.groupby("customer_id")["order_id"].nunique()
repeat_pct = (orders_per_cust > 1).mean() * 100
best_margin_cat = category["margin_pct"].idxmax(); low_margin_cat = category["margin_pct"].idxmin()
top3_share = top_products.head(3).sum() / revenue * 100
region_gap = (region.iloc[0] / region.iloc[-1])

md = f"""# Business Insights Report

> **Data note:** the dataset is **synthetic (computer-generated sample data)**, not real business data. These
> insights show *how* to read the dashboard; they do not describe a real company. Every number below is
> calculated from `data/cleaned_sales.csv` by `python/analysis.py`. Currency is INR (Rs.).

## 1. Headline KPIs
| KPI | Value |
|---|---|
| Total revenue | Rs. {fmt(revenue)} |
| Total orders | {fmt(orders)} |
| Total quantity sold | {fmt(qty)} units |
| Average order value | Rs. {fmt(revenue / orders)} |
| Total customers | {fmt(customers)} |
| Total profit (synthetic cost field) | Rs. {fmt(profit)} ({profit / revenue * 100:.1f}% margin) |

## 2. Which products generate the most revenue?
The best product is **{top_products.index[0]}** with Rs. {fmt(top_products.iloc[0])} ({share(top_products.iloc[0]):.1f}% of revenue).
The top 3 products ({", ".join(top_products.index[:3])}) together contribute {top3_share:.1f}% of revenue.

| Rank | Product | Revenue (Rs.) |
|---|---|---|
""" + "\n".join(f"| {i + 1} | {n} | {fmt(v)} |" for i, (n, v) in enumerate(top_products.items())) + f"""

## 3. Which region performs best?
**{region.index[0]}** is the top region with Rs. {fmt(region.iloc[0])} ({share(region.iloc[0]):.1f}% of revenue); the weakest is
**{region.index[-1]}** with Rs. {fmt(region.iloc[-1])} ({share(region.iloc[-1]):.1f}%). The best region earns {region_gap:.1f}x the weakest.
At state level the leader is **{state.index[0]}** (Rs. {fmt(state.iloc[0])}).

| Region | Revenue (Rs.) | Share |
|---|---|---|
""" + "\n".join(f"| {r} | {fmt(v)} | {share(v):.1f}% |" for r, v in region.items()) + f"""

## 4. Which month has the highest sales?
The highest month is **{best_month['year_month']}** (Rs. {fmt(best_month['revenue'])}, {int(best_month['orders'])} orders);
the lowest is **{worst_month['year_month']}** (Rs. {fmt(worst_month['revenue'])}).
October-December produce {q4_share:.1f}% of all revenue, and 2025 revenue is {growth:+.1f}% versus 2024.

## 5. Which categories contribute most?
| Category | Revenue (Rs.) | Share | Profit margin |
|---|---|---|---|
""" + "\n".join(f"| {c} | {fmt(r.revenue)} | {share(r.revenue):.1f}% | {r.margin_pct:.1f}% |" for c, r in category.iterrows()) + f"""

**{category.index[0]}** is the largest category. **{best_margin_cat}** has the highest margin ({category.loc[best_margin_cat, 'margin_pct']:.1f}%)
and **{low_margin_cat}** the lowest ({category.loc[low_margin_cat, 'margin_pct']:.1f}%). (Margins use the cost field of the synthetic dataset.)

## 6. Patterns management can observe
- Revenue is seasonal: the festive quarter (Oct-Dec) carries {q4_share:.1f}% of annual sales.
- Sales are concentrated: top 3 products = {top3_share:.1f}% of revenue; top region = {share(region.iloc[0]):.1f}%.
- {repeat_pct:.1f}% of customers placed more than one order; the rest bought once.
- Average order value is Rs. {fmt(revenue / orders)}; order count and revenue move together month to month (see chart 05).

## 7. Recommendations (based on the numbers above)
1. **Stock and promote for Q4.** Plan inventory and ad budget before October because that quarter carries {q4_share:.1f}% of revenue.
2. **Protect the best sellers.** Keep {top_products.index[0]} and the other top-3 products in stock; check supplier risk because of the {top3_share:.1f}% concentration.
3. **Grow the weakest region.** {region.index[-1]} generates only {share(region.iloc[-1]):.1f}% of revenue - test local offers or delivery improvements there.
4. **Review {low_margin_cat}.** It has the lowest margin; review pricing or supplier cost.
5. **Improve repeat purchases.** With {repeat_pct:.1f}% repeat customers, loyalty offers or email follow-ups could raise lifetime value.
6. **Raise average order value** with bundles (e.g. accessories with top products) since AOV is Rs. {fmt(revenue / orders)}.

## 8. Limitations
Synthetic data, one currency, no returns table, no marketing-spend data. Findings must be re-run on real data before being used for decisions.
"""
(ROOT / "reports" / "business_insights.md").write_text(md, encoding="utf-8")

print("KPIs:", json.dumps({k: v for k, v in kpis.items() if not isinstance(v, dict)}, indent=2))
print("Charts saved to", CHARTS)
