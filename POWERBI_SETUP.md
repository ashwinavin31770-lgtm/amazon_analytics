# ============================================================
# Power BI Setup Guide & DAX Measures
# Amazon E-Commerce Analytics Platform
# ============================================================

## STEP 1: Import CSV Files into Power BI
# File → Get Data → Text/CSV
# Import these files from powerbi_exports/ folder:
#   - fact_orders.csv         (fact table)
#   - fact_order_items.csv    (fact table)
#   - dim_customers.csv       (dimension)
#   - dim_products.csv        (dimension)
#   - dim_categories.csv      (dimension)
#   - agg_monthly_revenue.csv (pre-aggregated)
#   - agg_category_sales.csv  (pre-aggregated)

## STEP 2: Create Relationships (Model View)
# fact_orders[order_id]      → fact_order_items[order_id]   (1:many)
# fact_orders[customer_id]   → dim_customers[customer_id]   (many:1)
# fact_order_items[product_id]→ dim_products[product_id]    (many:1)
# dim_products[category_id]  → dim_categories[category_id] (many:1)

## STEP 3: Create Date Table (DAX)
# New Table → Date = CALENDARAUTO()

## STEP 4: DAX Measures
# ──────────────────────────────────────────────────────────

# REVENUE MEASURES
Total Revenue = 
    CALCULATE(
        SUM(fact_orders[total_amount]),
        fact_orders[status] <> "Cancelled",
        fact_orders[status] <> "Returned"
    )

Total Profit = 
    CALCULATE(
        SUM(fact_order_items[profit]),
        RELATED(fact_orders[status]) <> "Cancelled"
    )

Profit Margin % = 
    DIVIDE([Total Profit], [Total Revenue], 0) * 100

Avg Order Value = 
    CALCULATE(
        AVERAGEX(fact_orders, fact_orders[total_amount]),
        fact_orders[status] = "Delivered"
    )

MoM Revenue Growth = 
    VAR CurrentMonth = [Total Revenue]
    VAR PrevMonth = CALCULATE([Total Revenue], DATEADD('Date'[Date], -1, MONTH))
    RETURN DIVIDE(CurrentMonth - PrevMonth, PrevMonth, 0) * 100

YoY Revenue Growth = 
    VAR CurrentYear = [Total Revenue]
    VAR PrevYear = CALCULATE([Total Revenue], SAMEPERIODLASTYEAR('Date'[Date]))
    RETURN DIVIDE(CurrentYear - PrevYear, PrevYear, 0) * 100

# CUSTOMER MEASURES
Total Customers = DISTINCTCOUNT(fact_orders[customer_id])

New Customers = 
    CALCULATE(
        DISTINCTCOUNT(dim_customers[customer_id]),
        dim_customers[segment] = "New"
    )

Churn Risk Count = 
    CALCULATE(
        COUNT(dim_customers[customer_id]),
        dim_customers[churn_probability] > 0.7
    )

Avg Customer LTV = AVERAGE(dim_customers[lifetime_value])

Customer Retention Rate = 
    VAR RepeatCustomers = 
        CALCULATE(DISTINCTCOUNT(fact_orders[customer_id]),
                  fact_orders[order_date] >= DATE(2024,1,1))
    VAR TotalCustomers = DISTINCTCOUNT(dim_customers[customer_id])
    RETURN DIVIDE(RepeatCustomers, TotalCustomers, 0) * 100

# PRODUCT MEASURES
Units Sold = SUM(fact_order_items[quantity])

Return Rate % = 
    DIVIDE(
        CALCULATE(COUNT(fact_order_items[item_id]), fact_order_items[returned] = TRUE()),
        COUNT(fact_order_items[item_id]),
        0
    ) * 100

Low Stock Products = 
    CALCULATE(
        COUNT(dim_products[product_id]),
        dim_products[stock_quantity] < dim_products[reorder_level]
    )

Top Product Revenue = 
    CALCULATE(
        [Total Revenue],
        TOPN(1, dim_products, [Total Revenue], DESC)
    )

## STEP 5: Recommended Visuals
# Page 1 - Executive Overview:
#   - KPI Cards: Total Revenue, Profit, MoM Growth, Return Rate
#   - Line Chart: Monthly Revenue (agg_monthly_revenue)
#   - Donut: Revenue by Category (agg_category_sales)
#   - Bar: Customer Segments (dim_customers[segment])

# Page 2 - Product Intelligence:
#   - Matrix: Product × [Revenue, Units, Margin%, Rating]
#   - Scatter: Units Sold vs Margin %
#   - Bar: Top 10 Products by Revenue
#   - Card: Low Stock Products count

# Page 3 - Customer Analytics:
#   - Treemap: Customer Segments by Spend
#   - Bar: Churn Risk by Segment
#   - Table: At-Risk Customers with Actions
#   - Map: Revenue by State (India)

# Page 4 - Profitability:
#   - Waterfall: Revenue → Discounts → Tax → Shipping → Profit
#   - Line: Monthly Margin %
#   - Scatter: Product Cost vs Revenue

## STEP 6: Conditional Formatting
# Add color scales on margin columns:
#   - Red for margin < 15%
#   - Yellow for 15-25%
#   - Green for > 25%
