"""
Amazon E-Commerce Analytics Platform
Analytics Engine - KPIs - Churn - Forecasting - Insights
"""

from __future__ import annotations

import os
import sqlite3
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).resolve().parents[1]
DB_FILE = BASE_DIR / "database" / "analytics.db"
POWERBI_DIR = BASE_DIR / "powerbi_exports"


def get_conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_FILE)


def compute_kpis() -> dict:
    conn = get_conn()

    revenue_q = """
        WITH order_profit AS (
            SELECT order_id, ROUND(SUM(profit), 2) AS order_profit
            FROM order_items
            GROUP BY order_id
        )
        SELECT
            strftime('%Y-%m', o.order_date) AS month,
            COUNT(DISTINCT o.order_id) AS orders,
            COUNT(DISTINCT o.customer_id) AS customers,
            ROUND(SUM(o.total_amount), 2) AS revenue,
            ROUND(COALESCE(SUM(op.order_profit), 0), 2) AS profit,
            ROUND(AVG(o.total_amount), 2) AS aov
        FROM orders o
        LEFT JOIN order_profit op ON o.order_id = op.order_id
        WHERE o.status NOT IN ('Cancelled', 'Returned')
        GROUP BY strftime('%Y-%m', o.order_date)
        ORDER BY month
    """
    monthly = pd.read_sql(revenue_q, conn)

    total_revenue = monthly["revenue"].sum()
    total_profit = monthly["profit"].sum()
    avg_margin = round(total_profit / total_revenue * 100, 2) if total_revenue else 0

    if len(monthly) >= 2:
        last = monthly.iloc[-1]["revenue"]
        prev = monthly.iloc[-2]["revenue"]
        mom_gr = round((last - prev) / prev * 100, 2) if prev else 0
    else:
        mom_gr = 0

    ret_q = """
        SELECT COUNT(CASE WHEN returned = 1 THEN 1 END) * 100.0 / COUNT(*) AS return_rate
        FROM order_items
    """
    ret_rate = pd.read_sql(ret_q, conn).iloc[0, 0]

    cust_q = "SELECT segment, COUNT(*) AS cnt FROM customers GROUP BY segment"
    cust_seg = pd.read_sql(cust_q, conn).set_index("segment")["cnt"].to_dict()

    low_q = """
        SELECT COUNT(*) AS cnt
        FROM products
        WHERE stock_quantity < reorder_level AND is_active = 1
    """
    low_stock = pd.read_sql(low_q, conn).iloc[0, 0]

    churn_q = "SELECT COUNT(*) AS cnt FROM customers WHERE churn_probability > 0.7"
    churn_cnt = pd.read_sql(churn_q, conn).iloc[0, 0]

    conn.close()

    return {
        "total_revenue": round(total_revenue, 2),
        "total_profit": round(total_profit, 2),
        "avg_margin_pct": avg_margin,
        "mom_growth_pct": mom_gr,
        "avg_order_value": float(monthly["aov"].mean()) if len(monthly) else 0,
        "return_rate_pct": round(float(ret_rate), 2),
        "low_stock_products": int(low_stock),
        "churn_risk_customers": int(churn_cnt),
        "customer_segments": cust_seg,
        "monthly_trend": monthly.to_dict("records"),
    }


def product_performance() -> pd.DataFrame:
    conn = get_conn()
    q = """
        SELECT
            p.product_id,
            p.product_name,
            c.category_name,
            p.brand,
            p.selling_price,
            p.cost_price,
            p.stock_quantity,
            p.reorder_level,
            p.rating,
            p.review_count,
            COALESCE(SUM(CASE WHEN o.status NOT IN ('Cancelled', 'Returned') THEN oi.quantity ELSE 0 END), 0) AS units_sold,
            ROUND(COALESCE(SUM(CASE WHEN o.status NOT IN ('Cancelled', 'Returned') THEN oi.line_total ELSE 0 END), 0), 2) AS revenue,
            ROUND(COALESCE(SUM(CASE WHEN o.status NOT IN ('Cancelled', 'Returned') THEN oi.profit ELSE 0 END), 0), 2) AS profit,
            ROUND(
                COALESCE(SUM(CASE WHEN o.status NOT IN ('Cancelled', 'Returned') THEN oi.profit ELSE 0 END), 0) * 100.0
                / NULLIF(SUM(CASE WHEN o.status NOT IN ('Cancelled', 'Returned') THEN oi.line_total ELSE 0 END), 0),
                2
            ) AS margin_pct,
            ROUND(COALESCE(AVG(CASE WHEN o.status NOT IN ('Cancelled', 'Returned') THEN oi.discount_pct END), 0), 2) AS avg_discount_pct
        FROM products p
        LEFT JOIN categories c ON p.category_id = c.category_id
        LEFT JOIN order_items oi ON p.product_id = oi.product_id
        LEFT JOIN orders o ON oi.order_id = o.order_id
        GROUP BY
            p.product_id,
            p.product_name,
            c.category_name,
            p.brand,
            p.selling_price,
            p.cost_price,
            p.stock_quantity,
            p.reorder_level,
            p.rating,
            p.review_count
        ORDER BY revenue DESC
    """
    df = pd.read_sql(q, conn)
    conn.close()

    df["stock_status"] = df.apply(
        lambda r: "Out of Stock"
        if r.stock_quantity == 0
        else ("Low Stock" if r.stock_quantity < r.reorder_level else "In Stock"),
        axis=1,
    )
    df["action_label"] = df.apply(classify_product_action, axis=1)
    return df


def classify_product_action(row) -> str:
    if row["stock_quantity"] == 0:
        return "RESTOCK NOW"
    if row["stock_quantity"] < row["reorder_level"]:
        return "REORDER SOON"
    if row["margin_pct"] > 35 and row["units_sold"] > 100:
        return "PROMOTE"
    if row["margin_pct"] < 10 and row["units_sold"] < 20:
        return "REVIEW OR DISCONTINUE"
    if row["rating"] < 3.8:
        return "QUALITY REVIEW"
    if row["units_sold"] > 80 and row["avg_discount_pct"] > 10:
        return "REDUCE DISCOUNT"
    return "STABLE"


def churn_prediction() -> pd.DataFrame:
    conn = get_conn()
    q = """
        SELECT
            c.customer_id,
            c.customer_name,
            c.segment,
            c.city,
            c.state,
            c.total_orders,
            c.total_spent,
            c.churn_probability,
            JULIANDAY('now') - JULIANDAY(c.last_purchase_date) AS days_inactive,
            COUNT(DISTINCT o.order_id) AS order_count_6m,
            COALESCE(SUM(o.total_amount), 0) AS spend_6m,
            COALESCE(AVG(o.total_amount), 0) AS avg_order_6m
        FROM customers c
        LEFT JOIN orders o
            ON c.customer_id = o.customer_id
           AND o.order_date >= date('now', '-180 days')
           AND o.status NOT IN ('Cancelled', 'Returned')
        GROUP BY
            c.customer_id,
            c.customer_name,
            c.segment,
            c.city,
            c.state,
            c.total_orders,
            c.total_spent,
            c.churn_probability,
            c.last_purchase_date
    """
    df = pd.read_sql(q, conn)
    conn.close()

    features = ["total_orders", "total_spent", "days_inactive", "order_count_6m", "spend_6m", "avg_order_6m"]
    df[features] = df[features].fillna(0)

    X = df[features].values
    y = (df["churn_probability"] > 0.5).astype(int).values

    if X.shape[0] > 50:
        scaler = StandardScaler()
        X_sc = scaler.fit_transform(X)
        X_tr, _, y_tr, _ = train_test_split(X_sc, y, test_size=0.2, random_state=42)
        if len(np.unique(y_tr)) > 1:
            model = RandomForestClassifier(n_estimators=100, random_state=42)
            model.fit(X_tr, y_tr)
            df["ml_churn_score"] = model.predict_proba(X_sc)[:, 1]
        else:
            df["ml_churn_score"] = df["churn_probability"]
    else:
        df["ml_churn_score"] = df["churn_probability"]

    df["churn_risk"] = pd.cut(
        df["ml_churn_score"],
        bins=[0, 0.3, 0.6, 1.0],
        labels=["Low", "Medium", "High"],
        include_lowest=True,
    )
    df["retention_action"] = df.apply(retention_strategy, axis=1)
    return df.sort_values("ml_churn_score", ascending=False)


def retention_strategy(row) -> str:
    score = row["ml_churn_score"]
    days = row["days_inactive"]
    seg = row["segment"]
    if score > 0.8:
        if seg == "Premium":
            return "VIP win-back: 25% off, free shipping, personal outreach"
        return "Urgent re-engagement: 20% off coupon and flash-sale alert"
    if score > 0.6:
        if days > 90:
            return "Reminder campaign: we miss you plus 15% discount"
        return "Personalized email with new arrivals"
    if score > 0.4:
        return "Push notification for wishlist or recent categories"
    return "Loyalty-program nudge and monthly newsletter"


def revenue_forecast(periods: int = 3) -> pd.DataFrame:
    conn = get_conn()
    q = """
        SELECT
            strftime('%Y-%m', order_date) AS month,
            ROUND(SUM(total_amount), 2) AS revenue
        FROM orders
        WHERE status NOT IN ('Cancelled', 'Returned')
        GROUP BY strftime('%Y-%m', order_date)
        ORDER BY month
    """
    hist = pd.read_sql(q, conn)
    conn.close()

    if len(hist) < 3:
        hist["type"] = "Actual"
        return hist[["month", "revenue", "type"]]

    hist["t"] = np.arange(len(hist))
    hist["month_num"] = hist["t"] % 12 + 1
    hist["sin1"] = np.sin(2 * np.pi * hist["month_num"] / 12)
    hist["cos1"] = np.cos(2 * np.pi * hist["month_num"] / 12)

    X = hist[["t", "sin1", "cos1"]].values
    y = hist["revenue"].values

    model = GradientBoostingRegressor(n_estimators=200, learning_rate=0.05, random_state=42)
    model.fit(X, y)

    last_t = int(hist["t"].max())
    last_month = int(hist["month_num"].iloc[-1])
    last_period = pd.Period(hist["month"].iloc[-1], freq="M")

    rows = []
    for i in range(1, periods + 1):
        t = last_t + i
        mn = (last_month + i - 1) % 12 + 1
        pred = round(float(model.predict([[t, np.sin(2 * np.pi * mn / 12), np.cos(2 * np.pi * mn / 12)]])[0]), 2)
        month_label = str(last_period + i)
        rows.append({"month": month_label, "revenue": pred, "type": "Forecast"})

    hist["type"] = "Actual"
    return pd.concat([hist[["month", "revenue", "type"]], pd.DataFrame(rows)], ignore_index=True)


def generate_insights(kpis: dict, products_df: pd.DataFrame, churn_df: pd.DataFrame) -> list[dict]:
    insights: list[dict] = []

    if len(kpis["monthly_trend"]) >= 2:
        mom = kpis["mom_growth_pct"]
        if mom < -5:
            insights.append(
                {
                    "type": "Alert",
                    "title": "Revenue Declining",
                    "detail": f"MoM revenue dropped {abs(mom):.1f}%. Review category performance and stock levels.",
                    "priority": "High",
                }
            )
        elif mom > 10:
            insights.append(
                {
                    "type": "Opportunity",
                    "title": "Strong Revenue Growth",
                    "detail": f"Revenue grew {mom:.1f}% MoM. Increase focus on top-performing products.",
                    "priority": "Medium",
                }
            )

    if kpis["avg_margin_pct"] < 20:
        insights.append(
            {
                "type": "Warning",
                "title": "Thin Profit Margins",
                "detail": f"Average margin is {kpis['avg_margin_pct']}%. Review pricing and supplier costs.",
                "priority": "High",
            }
        )

    if kpis["return_rate_pct"] > 8:
        insights.append(
            {
                "type": "Action",
                "title": "High Return Rate",
                "detail": f"Return rate is {kpis['return_rate_pct']:.1f}%. Audit product descriptions and packaging.",
                "priority": "High",
            }
        )

    if kpis["low_stock_products"] > 3:
        insights.append(
            {
                "type": "Inventory",
                "title": "Low-Stock Risk",
                "detail": f"{kpis['low_stock_products']} products are below reorder level.",
                "priority": "High",
            }
        )

    if kpis["churn_risk_customers"] > 50:
        insights.append(
            {
                "type": "Churn Risk",
                "title": "Customer Churn Alert",
                "detail": f"{kpis['churn_risk_customers']} customers are at high churn risk.",
                "priority": "High",
            }
        )

    promotable = products_df[products_df["action_label"] == "PROMOTE"].head(3)
    if not promotable.empty:
        insights.append(
            {
                "type": "Opportunity",
                "title": "Promote These Products",
                "detail": "High-margin, high-volume products ready for promotion: "
                + ", ".join(promotable["product_name"].tolist()),
                "priority": "Medium",
            }
        )

    return insights


def export_for_powerbi() -> list[Path]:
    POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_conn()

    tables = {
        "fact_orders": "SELECT * FROM orders",
        "fact_order_items": "SELECT * FROM order_items",
        "dim_customers": "SELECT * FROM customers",
        "dim_products": "SELECT * FROM products",
        "dim_categories": "SELECT * FROM categories",
        "dim_campaigns": "SELECT * FROM marketing_campaigns",
        "agg_monthly_revenue": """
            WITH order_profit AS (
                SELECT order_id, ROUND(SUM(profit), 2) AS order_profit
                FROM order_items
                GROUP BY order_id
            )
            SELECT
                strftime('%Y-%m', o.order_date) AS month,
                COUNT(DISTINCT o.order_id) AS orders,
                ROUND(SUM(o.total_amount), 2) AS revenue,
                ROUND(COALESCE(SUM(op.order_profit), 0), 2) AS profit
            FROM orders o
            LEFT JOIN order_profit op ON o.order_id = op.order_id
            WHERE o.status NOT IN ('Cancelled', 'Returned')
            GROUP BY strftime('%Y-%m', o.order_date)
            ORDER BY month
        """,
        "agg_category_sales": """
            SELECT
                c.category_name,
                ROUND(SUM(oi.line_total), 2) AS revenue,
                ROUND(SUM(oi.profit), 2) AS profit,
                SUM(oi.quantity) AS units_sold
            FROM order_items oi
            JOIN orders o ON oi.order_id = o.order_id
            JOIN products p ON oi.product_id = p.product_id
            JOIN categories c ON p.category_id = c.category_id
            WHERE o.status NOT IN ('Cancelled', 'Returned')
            GROUP BY c.category_name
        """,
    }

    exported: list[Path] = []
    for name, query in tables.items():
        df = pd.read_sql(query, conn)
        path = POWERBI_DIR / f"{name}.csv"
        df.to_csv(path, index=False)
        exported.append(path)
        print(f"  Exported {name}.csv ({len(df)} rows)")

    conn.close()
    return exported


if __name__ == "__main__":
    print("=" * 60)
    print("  AMAZON ANALYTICS ENGINE")
    print("=" * 60)

    print("\n[1] Computing KPIs...")
    kpis = compute_kpis()
    print(f"  Revenue: {kpis['total_revenue']:,.0f}")
    print(f"  Profit:  {kpis['total_profit']:,.0f} ({kpis['avg_margin_pct']}%)")
    print(f"  MoM Growth: {kpis['mom_growth_pct']}%")
    print(f"  Return Rate: {kpis['return_rate_pct']}%")

    print("\n[2] Product Performance...")
    prod_df = product_performance()
    print(prod_df[["product_name", "units_sold", "revenue", "action_label"]].head(8).to_string(index=False))

    print("\n[3] Churn Prediction...")
    churn_df = churn_prediction()
    print(churn_df[["customer_name", "segment", "churn_risk", "retention_action"]].head(8).to_string(index=False))

    print("\n[4] Revenue Forecast...")
    fc = revenue_forecast(3)
    print(fc.tail(6).to_string(index=False))

    print("\n[5] Business Insights...")
    for ins in generate_insights(kpis, prod_df, churn_df):
        print(f"  {ins['type']} [{ins['priority']}] {ins['title']}")
        print(f"    -> {ins['detail']}")

    print("\n[6] Exporting Power BI CSVs...")
    export_for_powerbi()
