# Amazon E-Commerce Analytics Platform

> AI-powered business intelligence platform built with Python · MySQL · Power BI · scikit-learn

---

## Architecture

```
amazon_analytics/
├── database/
│   ├── schema.sql              # MySQL schema (8 tables + 4 views)
│   ├── seed_data.py            # Synthetic data generator (3,000 orders, 500 customers)
│   └── analytics.db            # SQLite database (portable, no MySQL needed)
├── backend/
│   ├── analytics_engine.py     # Core: KPIs, ML churn, forecasting, insights
│   └── app.py                  # Dash web server (localhost:8050)
├── powerbi_exports/
│   ├── fact_orders.csv         # 3,000 orders
│   ├── fact_order_items.csv    # 5,808 line items
│   ├── dim_customers.csv       # 500 customers
│   ├── dim_products.csv        # 20 products
│   ├── dim_categories.csv      # 10 categories
│   ├── dim_campaigns.csv       # 10 campaigns
│   ├── agg_monthly_revenue.csv # 18-month summary
│   ├── agg_category_sales.csv  # Category breakdown
│   └── POWERBI_SETUP.md        # DAX measures + setup guide
└── README.md
```

---

## Quick Start

```bash
# 1. Install dependencies
pip install pandas numpy scikit-learn plotly dash dash-bootstrap-components \
            sqlalchemy mysql-connector-python faker openpyxl

# 2. Seed the database
python database/seed_data.py

# 3. Run analytics engine (CLI)
python backend/analytics_engine.py

# 4. Launch Dash web app
python backend/app.py
# → Open http://localhost:8050

# 5. Power BI: import CSVs from powerbi_exports/
```

---

## MySQL Setup (production)

```sql
-- Run schema
mysql -u root -p < database/schema.sql

-- Update DB_FILE in seed_data.py and analytics_engine.py
-- Replace sqlite3 with mysql.connector
```

---

## ML Models

| Model | Purpose | Library |
|-------|---------|---------|
| Random Forest Classifier | Churn probability scoring | scikit-learn |
| Gradient Boosting Regressor | Revenue forecasting | scikit-learn |
| Seasonal Features | sin/cos month encoding | numpy |
| StandardScaler | Feature normalization | scikit-learn |

---

## Key Metrics Tracked

- **Revenue**: Gross / Net / MoM growth / YoY growth
- **Profitability**: Margin %, profit per category/product
- **Customer**: LTV, segmentation, churn score, retention actions
- **Products**: Units sold, revenue rank, stock status, action labels
- **Operations**: Return rate, payment methods, order channels

---

## Power BI Integration

Import CSVs → Create star schema relationships → Apply DAX measures → Build dashboards.
See `powerbi_exports/POWERBI_SETUP.md` for full DAX formulas.

---

## Business Insights Engine

The `generate_insights()` function automatically flags:
- Revenue decline alerts (MoM < -5%)
- Thin margin warnings (< 20%)
- High return rate alerts (> 8%)
- Low stock notifications
- Churn risk customer alerts
- Product promotion opportunities
