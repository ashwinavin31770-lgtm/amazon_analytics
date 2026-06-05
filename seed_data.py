"""
Amazon E-Commerce Analytics Platform
Data Generator and SQLite Seeder
Generates realistic 18-month synthetic dataset
"""

from __future__ import annotations

import random
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

BASE_DIR = Path(__file__).resolve().parents[1]
DB_FILE = BASE_DIR / "database" / "analytics.db"
START_DATE = date(2023, 1, 1)
END_DATE = date(2024, 6, 30)

CATEGORIES = [
    (1, "Electronics", None),
    (2, "Smartphones", 1),
    (3, "Laptops", 1),
    (4, "Clothing", None),
    (5, "Men's Fashion", 4),
    (6, "Women's Fashion", 4),
    (7, "Home & Kitchen", None),
    (8, "Appliances", 7),
    (9, "Books", None),
    (10, "Sports & Fitness", None),
]

PRODUCTS_TEMPLATE = [
    ("P001", "Samsung Galaxy S23", 2, "Samsung", 35000, 62999, 74999, 150),
    ("P002", "iPhone 15 Pro", 2, "Apple", 65000, 119999, 129999, 80),
    ("P003", "OnePlus 12", 2, "OnePlus", 28000, 49999, 54999, 120),
    ("P004", "Dell XPS 15 Laptop", 3, "Dell", 55000, 89999, 99999, 60),
    ("P005", "MacBook Air M3", 3, "Apple", 75000, 114999, 124999, 40),
    ("P006", "HP Pavilion Laptop", 3, "HP", 30000, 52999, 59999, 90),
    ("P007", "Men's Formal Shirt", 5, "Arrow", 600, 1499, 1999, 300),
    ("P008", "Women's Kurti Set", 6, "Biba", 800, 1899, 2499, 250),
    ("P009", "Running Shoes", 10, "Nike", 2500, 5999, 7999, 200),
    ("P010", "Mixer Grinder 750W", 8, "Bajaj", 1800, 3499, 4499, 180),
    ("P011", "Air Fryer 5L", 8, "Philips", 3500, 7499, 9999, 90),
    ("P012", "Atomic Habits (Book)", 9, "Penguin", 150, 499, 599, 500),
    ("P013", "Yoga Mat Premium", 10, "Decathlon", 600, 1299, 1799, 220),
    ("P014", "Wireless Earbuds", 1, "boAt", 900, 2499, 3499, 280),
    ("P015", "Smart Watch Series 8", 1, "Noise", 2200, 5499, 6999, 130),
    ("P016", '4K LED Smart TV 55"', 1, "LG", 25000, 49999, 59999, 70),
    ("P017", "Bluetooth Speaker", 1, "JBL", 2000, 4999, 6499, 160),
    ("P018", "Protein Powder 2kg", 10, "MuscleBlaze", 1200, 2799, 3499, 300),
    ("P019", "Winter Jacket Men", 5, "Woodland", 2500, 5999, 7999, 140),
    ("P020", "Non-Stick Cookware Set", 7, "Prestige", 1500, 3299, 4499, 110),
]

CITIES = [
    ("Mumbai", "Maharashtra"),
    ("Delhi", "Delhi"),
    ("Bengaluru", "Karnataka"),
    ("Hyderabad", "Telangana"),
    ("Chennai", "Tamil Nadu"),
    ("Kolkata", "West Bengal"),
    ("Pune", "Maharashtra"),
    ("Ahmedabad", "Gujarat"),
    ("Jaipur", "Rajasthan"),
    ("Surat", "Gujarat"),
    ("Lucknow", "Uttar Pradesh"),
    ("Bhopal", "Madhya Pradesh"),
]

PAYMENT_METHODS = ["Credit Card", "Debit Card", "UPI", "NetBanking", "COD", "Wallet"]
CHANNELS = ["Web", "Mobile App", "Alexa", "3rd Party"]
ORDER_STATUSES = ["Delivered", "Delivered", "Delivered", "Shipped", "Processing", "Returned", "Cancelled"]


def random_date(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))


def random_datetime(start: date, end: date) -> datetime:
    d = random_date(start, end)
    return datetime(d.year, d.month, d.day, random.randint(6, 23), random.randint(0, 59))


def build_customers(n: int = 500) -> pd.DataFrame:
    rows = []
    for i in range(1, n + 1):
        reg_date = random_date(date(2022, 1, 1), END_DATE)
        last_date = random_date(reg_date, END_DATE)
        orders_n = random.randint(1, 40)
        spent = round(random.uniform(500, 250000), 2)
        churn_p = round(random.uniform(0, 1), 4)
        if churn_p > 0.7:
            segment = "At-Risk"
        elif orders_n > 15:
            segment = "Premium"
        elif orders_n > 5:
            segment = "Regular"
        else:
            segment = "New"
        city, state = random.choice(CITIES)
        rows.append(
            {
                "customer_id": f"CUST{i:04d}",
                "customer_name": f"Customer_{i}",
                "email": f"customer{i}@example.com",
                "phone": f"9{random.randint(100000000, 999999999)}",
                "segment": segment,
                "city": city,
                "state": state,
                "country": "India",
                "registration_date": reg_date,
                "last_purchase_date": last_date,
                "total_orders": orders_n,
                "total_spent": spent,
                "lifetime_value": round(spent * 1.2, 2),
                "churn_probability": churn_p,
            }
        )
    return pd.DataFrame(rows)


def build_categories() -> pd.DataFrame:
    return pd.DataFrame(
        [{"category_id": cid, "category_name": name, "parent_id": parent} for cid, name, parent in CATEGORIES]
    )


def build_products() -> pd.DataFrame:
    rows = []
    for pid, name, cat, brand, cost, price, mrp, stock in PRODUCTS_TEMPLATE:
        rows.append(
            {
                "product_id": pid,
                "product_name": name,
                "category_id": cat,
                "brand": brand,
                "sku": f"SKU-{pid}",
                "cost_price": cost,
                "selling_price": price,
                "mrp": mrp,
                "rating": round(random.uniform(3.5, 5.0), 2),
                "review_count": random.randint(50, 5000),
                "stock_quantity": stock,
                "reorder_level": 30,
                "is_active": True,
                "launch_date": random_date(date(2022, 1, 1), date(2023, 6, 1)),
            }
        )
    return pd.DataFrame(rows)


def build_orders_and_items(customers_df: pd.DataFrame, products_df: pd.DataFrame, n_orders: int = 3000):
    products = products_df.to_dict("records")
    customers = customers_df["customer_id"].tolist()
    orders, items = [], []

    for i in range(1, n_orders + 1):
        oid = f"ORD{i:06d}"
        cid = random.choice(customers)
        o_dt = random_datetime(START_DATE, END_DATE)
        status = random.choices(ORDER_STATUSES, weights=[50, 10, 10, 10, 5, 10, 5])[0]
        method = random.choice(PAYMENT_METHODS)
        channel = random.choices(CHANNELS, weights=[40, 45, 5, 10])[0]

        n_items = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 12, 8, 5])[0]
        chosen = random.sample(products, min(n_items, len(products)))

        subtotal = 0.0
        discount = 0.0
        promo = None
        if random.random() < 0.2:
            promo = random.choice(["SAVE10", "FLAT200", "FESTIVE15", "NEW20", "PRIME5"])

        for prod in chosen:
            qty = random.randint(1, 3)
            u_prc = prod["selling_price"]
            disc_pct = {"SAVE10": 10, "FLAT200": 5, "FESTIVE15": 15, "NEW20": 20, "PRIME5": 5}.get(promo, 0)
            line = round(u_prc * qty * (1 - disc_pct / 100), 2)
            returned = status == "Returned" and random.random() < 0.4
            items.append(
                {
                    "order_id": oid,
                    "product_id": prod["product_id"],
                    "quantity": qty,
                    "unit_price": u_prc,
                    "discount_pct": disc_pct,
                    "line_total": line,
                    "cost_price": prod["cost_price"],
                    "returned": returned,
                    "return_reason": random.choice(
                        ["Defective", "Wrong item", "Not as described", "Changed mind", "Better price elsewhere", None]
                    )
                    if returned
                    else None,
                }
            )
            subtotal += line
            discount += round(u_prc * qty * disc_pct / 100, 2)

        tax = round(subtotal * 0.18, 2)
        shipping = 0 if subtotal > 499 else 49
        total = round(subtotal + tax + shipping, 2)
        delivery_date = (
            datetime(o_dt.year, o_dt.month, o_dt.day) + timedelta(days=random.randint(2, 7))
            if status == "Delivered"
            else None
        )
        city, state = random.choice(CITIES)
        orders.append(
            {
                "order_id": oid,
                "customer_id": cid,
                "order_date": o_dt,
                "delivery_date": delivery_date,
                "status": status,
                "payment_method": method,
                "shipping_address": f"{city}, {state}",
                "subtotal": round(subtotal, 2),
                "discount_amount": round(discount, 2),
                "tax_amount": tax,
                "shipping_cost": shipping,
                "total_amount": total,
                "promo_code": promo,
                "channel": channel,
            }
        )

    return pd.DataFrame(orders), pd.DataFrame(items)


def build_campaigns() -> pd.DataFrame:
    rows = []
    names = [
        "Diwali Mega Sale",
        "Summer Clearance",
        "New Year Flash",
        "Republic Day",
        "Holi Fiesta",
        "Back-to-School",
        "IPL Season Sale",
        "Monsoon Deals",
        "Prime Day India",
        "Black Friday",
    ]
    for i, name in enumerate(names, 1):
        budget = random.randint(50000, 500000)
        spend = round(budget * random.uniform(0.7, 1.0), 2)
        impr = random.randint(100000, 2000000)
        clicks = int(impr * random.uniform(0.02, 0.08))
        conv = int(clicks * random.uniform(0.03, 0.12))
        rev = conv * random.randint(500, 5000)
        rows.append(
            {
                "campaign_id": f"CAMP{i:03d}",
                "campaign_name": name,
                "channel": random.choice(["Email", "Social", "Search", "Display", "Affiliate"]),
                "start_date": random_date(START_DATE, END_DATE),
                "end_date": random_date(START_DATE, END_DATE),
                "budget": budget,
                "spend": spend,
                "impressions": impr,
                "clicks": clicks,
                "conversions": conv,
                "revenue": rev,
                "status": random.choice(["Completed", "Active", "Paused"]),
            }
        )
    return pd.DataFrame(rows)


def seed_database():
    print("Generating synthetic data...")
    customers_df = build_customers(500)
    categories_df = build_categories()
    products_df = build_products()
    orders_df, items_df = build_orders_and_items(customers_df, products_df, 3000)
    campaigns_df = build_campaigns()

    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)

    customers_df.assign(
        registration_date=customers_df["registration_date"].astype(str),
        last_purchase_date=customers_df["last_purchase_date"].astype(str),
    ).to_sql("customers", conn, if_exists="replace", index=False)

    categories_df.to_sql("categories", conn, if_exists="replace", index=False)

    products_df.assign(launch_date=products_df["launch_date"].astype(str)).to_sql(
        "products", conn, if_exists="replace", index=False
    )

    orders_df.assign(
        order_date=orders_df["order_date"].astype(str),
        delivery_date=orders_df["delivery_date"].astype(str),
    ).to_sql("orders", conn, if_exists="replace", index=False)

    items_df["profit"] = items_df["line_total"] - items_df["cost_price"] * items_df["quantity"]
    items_df.to_sql("order_items", conn, if_exists="replace", index=False)

    campaigns_df.assign(
        start_date=campaigns_df["start_date"].astype(str),
        end_date=campaigns_df["end_date"].astype(str),
    ).to_sql("marketing_campaigns", conn, if_exists="replace", index=False)

    conn.commit()
    conn.close()
    print(f"Database seeded at {DB_FILE}")
    return customers_df, products_df, orders_df, items_df, campaigns_df


if __name__ == "__main__":
    seed_database()
