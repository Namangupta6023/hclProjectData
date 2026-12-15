"""
generate_sample_data.py
-----------------------
Creates data/raw_sales.csv  --  a SYNTHETIC (computer-generated) retail / e-commerce dataset.

IMPORTANT: This is NOT real business data. The Kaggle website could not be reached
from the build environment, so a realistic sample was generated with a fixed random
seed (42) so that anyone can reproduce exactly the same file.

The file is deliberately "dirty" (duplicates, missing values, mixed date formats,
negative amounts, bad quantities, misspelt regions) so that the cleaning step in
data_cleaning.py has real problems to fix.

If you download a real Kaggle dataset instead, save it as data/raw_sales.csv with the
same column names and the rest of the project will still work.
"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(42)          # fixed seed -> reproducible

# ---------- master data ----------
# (product, category, base unit price in INR, cost as fraction of price)
PRODUCTS = [
    ("Wireless Earbuds", "Electronics", 2499, 0.62), ("Smartphone", "Electronics", 18999, 0.80),
    ("Bluetooth Speaker", "Electronics", 3299, 0.64), ("Smart Watch", "Electronics", 5999, 0.66),
    ("Power Bank", "Electronics", 1499, 0.60),
    ("Men's T-Shirt", "Clothing", 599, 0.45), ("Women's Kurta", "Clothing", 1199, 0.50),
    ("Denim Jeans", "Clothing", 1799, 0.52), ("Running Shoes", "Clothing", 2999, 0.55),
    ("Winter Jacket", "Clothing", 3499, 0.58),
    ("Air Fryer", "Home & Kitchen", 6499, 0.68), ("Mixer Grinder", "Home & Kitchen", 3199, 0.65),
    ("Cookware Set", "Home & Kitchen", 2499, 0.60), ("Bed Sheet Set", "Home & Kitchen", 1299, 0.50),
    ("LED Desk Lamp", "Home & Kitchen", 899, 0.52),
    ("Face Wash", "Beauty", 299, 0.40), ("Moisturizer", "Beauty", 549, 0.42),
    ("Perfume", "Beauty", 1499, 0.45), ("Hair Dryer", "Beauty", 1799, 0.62),
    ("Lipstick", "Beauty", 699, 0.38),
    ("Programming Textbook", "Books & Stationery", 799, 0.60), ("Notebook Pack", "Books & Stationery", 349, 0.55),
    ("Fountain Pen", "Books & Stationery", 499, 0.50), ("Backpack", "Books & Stationery", 1399, 0.55),
    ("Planner", "Books & Stationery", 399, 0.48),
    ("Yoga Mat", "Sports", 899, 0.50), ("Dumbbell Set", "Sports", 2499, 0.62),
    ("Cricket Bat", "Sports", 2199, 0.58), ("Football", "Sports", 799, 0.52),
    ("Fitness Band", "Sports", 1999, 0.64),
]
STATE_TO_REGION = {
    "Delhi": "North", "Punjab": "North", "Uttar Pradesh": "North", "Haryana": "North",
    "Karnataka": "South", "Tamil Nadu": "South", "Kerala": "South", "Telangana": "South",
    "West Bengal": "East", "Odisha": "East", "Bihar": "East",
    "Maharashtra": "West", "Gujarat": "West", "Rajasthan": "West",
    "Madhya Pradesh": "Central", "Chhattisgarh": "Central",
}
STATES = list(STATE_TO_REGION)
STATE_W = np.array([8, 3, 7, 3, 9, 8, 4, 5, 6, 2, 3, 11, 6, 3, 3, 1], dtype=float)
STATE_W /= STATE_W.sum()
CAT_W = {"Electronics": 1.3, "Clothing": 1.4, "Home & Kitchen": 1.0,
         "Beauty": 0.9, "Books & Stationery": 0.6, "Sports": 0.8}

# ---------- build clean order lines ----------
N_ORDERS = 3600
dates = pd.date_range("2024-01-01", "2025-12-31", freq="D")
season = {1: .9, 2: .85, 3: .95, 4: .95, 5: 1.0, 6: .9, 7: .95, 8: 1.0, 9: 1.05, 10: 1.25, 11: 1.5, 12: 1.4}
w = np.array([season[d.month] * (1 + 0.012 * ((d.year - 2024) * 12 + d.month - 1)) for d in dates])
w /= w.sum()
order_dates = rng.choice(dates, size=N_ORDERS, p=w)
order_states = rng.choice(STATES, size=N_ORDERS, p=STATE_W)
order_cust = rng.choice([f"C{1001 + i}" for i in range(900)], size=N_ORDERS)
prod_w = np.array([CAT_W[p[1]] * rng.uniform(0.5, 1.5) / (1 + p[2] / 6000) for p in PRODUCTS])
prod_w /= prod_w.sum()

rows = []
for i in range(N_ORDERS):
    oid = f"ORD-{100001 + i}"
    n_lines = rng.choice([1, 2, 3], p=[0.70, 0.22, 0.08])
    for p_idx in rng.choice(len(PRODUCTS), size=n_lines, replace=False, p=prod_w):
        name, cat, base, cr = PRODUCTS[p_idx]
        qty = int(rng.choice([1, 2, 3, 4, 5], p=[.55, .22, .12, .07, .04]))
        price = round(base * rng.uniform(0.92, 1.08), 2)
        cost = round(base * cr * rng.uniform(0.97, 1.03), 2)
        rows.append(dict(order_id=oid, order_date=pd.Timestamp(order_dates[i]), product_name=name,
                         category=cat, quantity=qty, unit_price=price, unit_cost=cost,
                         sales_amount=round(qty * price, 2), region=STATE_TO_REGION[order_states[i]],
                         state=order_states[i], customer_id=order_cust[i]))
df = pd.DataFrame(rows)

# ---------- inject realistic data-quality problems ----------
df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")
df = df.astype({"quantity": "object", "customer_id": "object", "region": "object"})
idx = iter(rng.permutation(len(df)))
def take(n): return [next(idx) for _ in range(n)]

for i in take(400):                       # day/month/year with slashes
    df.at[i, "order_date"] = pd.to_datetime(df.at[i, "order_date"]).strftime("%d/%m/%Y")
for i in take(150):                       # 05-Mar-2025 style
    df.at[i, "order_date"] = pd.to_datetime(df.at[i, "order_date"]).strftime("%d-%b-%Y")
for i, bad in zip(take(15), ["N/A", "unknown", "2025-13-45"] * 5):
    df.at[i, "order_date"] = bad          # impossible dates
for i in take(30):                        # negative sales amounts
    df.at[i, "sales_amount"] = -abs(df.at[i, "sales_amount"])
for i in take(25):                        # sales amount does not equal qty * price
    df.at[i, "sales_amount"] = round(df.at[i, "sales_amount"] * rng.uniform(0.5, 1.5), 2)
for i, q in zip(take(25), [0] * 15 + [-1, -2] * 5):   # invalid quantities
    df.at[i, "quantity"] = q
for i in take(8):                         # invalid unit price
    df.at[i, "unit_price"] = 0
for i in take(40):                        # missing customer id
    df.at[i, "customer_id"] = np.nan
for i in take(50):                        # missing region
    df.at[i, "region"] = np.nan
for i, v in zip(take(80), ["north", "NORTH ", "Nrth", "south", "WEST", "East ", "Sth", "cntrl"] * 10):
    df.at[i, "region"] = v                # misspelt / badly formatted region
for i in take(30):                        # stray spaces in product names
    df.at[i, "product_name"] = df.at[i, "product_name"] + " "

dups = df.sample(120, random_state=7)     # exact duplicate rows
df = pd.concat([df, dups]).sample(frac=1, random_state=11).reset_index(drop=True)

out = ROOT / "data" / "raw_sales.csv"
df.to_csv(out, index=False)
print(f"Saved {len(df):,} rows -> {out}  (SYNTHETIC data, seed=42)")
