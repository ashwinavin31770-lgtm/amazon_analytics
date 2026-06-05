-- ============================================================
-- Amazon E-Commerce Analytics Platform
-- MySQL Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS amazon_analytics;
USE amazon_analytics;

-- ─────────────────────────────────────────
-- 1. CUSTOMERS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS customers (
    customer_id       VARCHAR(20)  PRIMARY KEY,
    customer_name     VARCHAR(100) NOT NULL,
    email             VARCHAR(150) UNIQUE,
    phone             VARCHAR(20),
    segment           ENUM('Premium','Regular','New','At-Risk') DEFAULT 'New',
    city              VARCHAR(80),
    state             VARCHAR(80),
    country           VARCHAR(60) DEFAULT 'India',
    registration_date DATE,
    last_purchase_date DATE,
    total_orders      INT DEFAULT 0,
    total_spent       DECIMAL(12,2) DEFAULT 0.00,
    lifetime_value    DECIMAL(12,2) DEFAULT 0.00,
    churn_probability DECIMAL(5,4)  DEFAULT 0.0000,
    created_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────
-- 2. CATEGORIES
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS categories (
    category_id   INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(80)  NOT NULL,
    parent_id     INT          DEFAULT NULL,
    description   TEXT,
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_id) REFERENCES categories(category_id)
);

-- ─────────────────────────────────────────
-- 3. PRODUCTS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    product_id       VARCHAR(20)    PRIMARY KEY,
    product_name     VARCHAR(200)   NOT NULL,
    category_id      INT,
    brand            VARCHAR(100),
    sku              VARCHAR(50)    UNIQUE,
    cost_price       DECIMAL(10,2)  NOT NULL,
    selling_price    DECIMAL(10,2)  NOT NULL,
    mrp              DECIMAL(10,2),
    rating           DECIMAL(3,2)   DEFAULT 0.00,
    review_count     INT            DEFAULT 0,
    stock_quantity   INT            DEFAULT 0,
    reorder_level    INT            DEFAULT 50,
    supplier_id      VARCHAR(20),
    is_active        BOOLEAN        DEFAULT TRUE,
    launch_date      DATE,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
);

-- ─────────────────────────────────────────
-- 4. ORDERS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
    order_id         VARCHAR(20)   PRIMARY KEY,
    customer_id      VARCHAR(20)   NOT NULL,
    order_date       DATETIME      NOT NULL,
    delivery_date    DATETIME,
    status           ENUM('Pending','Processing','Shipped','Delivered','Returned','Cancelled') DEFAULT 'Pending',
    payment_method   ENUM('Credit Card','Debit Card','UPI','NetBanking','COD','Wallet') DEFAULT 'UPI',
    shipping_address TEXT,
    subtotal         DECIMAL(12,2) DEFAULT 0.00,
    discount_amount  DECIMAL(10,2) DEFAULT 0.00,
    tax_amount       DECIMAL(10,2) DEFAULT 0.00,
    shipping_cost    DECIMAL(8,2)  DEFAULT 0.00,
    total_amount     DECIMAL(12,2) DEFAULT 0.00,
    promo_code       VARCHAR(30),
    channel          ENUM('Web','Mobile App','Alexa','3rd Party') DEFAULT 'Web',
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ─────────────────────────────────────────
-- 5. ORDER ITEMS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS order_items (
    item_id       BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id      VARCHAR(20)   NOT NULL,
    product_id    VARCHAR(20)   NOT NULL,
    quantity      INT           NOT NULL DEFAULT 1,
    unit_price    DECIMAL(10,2) NOT NULL,
    discount_pct  DECIMAL(5,2)  DEFAULT 0.00,
    line_total    DECIMAL(12,2) NOT NULL,
    cost_price    DECIMAL(10,2) NOT NULL,
    profit        DECIMAL(10,2) GENERATED ALWAYS AS (line_total - (cost_price * quantity)) STORED,
    returned      BOOLEAN       DEFAULT FALSE,
    return_reason VARCHAR(200),
    FOREIGN KEY (order_id)   REFERENCES orders(order_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- ─────────────────────────────────────────
-- 6. INVENTORY TRANSACTIONS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS inventory_transactions (
    txn_id         BIGINT AUTO_INCREMENT PRIMARY KEY,
    product_id     VARCHAR(20) NOT NULL,
    txn_type       ENUM('Inbound','Outbound','Adjustment','Return') NOT NULL,
    quantity       INT         NOT NULL,
    reference_id   VARCHAR(30),
    notes          TEXT,
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- ─────────────────────────────────────────
-- 7. MARKETING CAMPAIGNS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS marketing_campaigns (
    campaign_id    VARCHAR(20)   PRIMARY KEY,
    campaign_name  VARCHAR(150)  NOT NULL,
    channel        ENUM('Email','Social','Search','Display','Affiliate') DEFAULT 'Email',
    start_date     DATE,
    end_date       DATE,
    budget         DECIMAL(12,2) DEFAULT 0.00,
    spend          DECIMAL(12,2) DEFAULT 0.00,
    impressions    BIGINT        DEFAULT 0,
    clicks         BIGINT        DEFAULT 0,
    conversions    INT           DEFAULT 0,
    revenue        DECIMAL(12,2) DEFAULT 0.00,
    status         ENUM('Draft','Active','Paused','Completed') DEFAULT 'Draft',
    created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ─────────────────────────────────────────
-- 8. PRODUCT REVIEWS
-- ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS product_reviews (
    review_id    BIGINT AUTO_INCREMENT PRIMARY KEY,
    product_id   VARCHAR(20) NOT NULL,
    customer_id  VARCHAR(20) NOT NULL,
    rating       TINYINT     NOT NULL CHECK (rating BETWEEN 1 AND 5),
    title        VARCHAR(200),
    body         TEXT,
    verified     BOOLEAN DEFAULT FALSE,
    helpful_votes INT DEFAULT 0,
    review_date  DATE,
    sentiment    ENUM('Positive','Neutral','Negative') DEFAULT 'Neutral',
    FOREIGN KEY (product_id)  REFERENCES products(product_id),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- ─────────────────────────────────────────
-- ANALYTICS VIEWS
-- ─────────────────────────────────────────

-- Monthly Revenue Summary
CREATE OR REPLACE VIEW vw_monthly_revenue AS
SELECT
    DATE_FORMAT(o.order_date, '%Y-%m') AS month,
    COUNT(DISTINCT o.order_id)          AS total_orders,
    COUNT(DISTINCT o.customer_id)       AS unique_customers,
    ROUND(SUM(o.total_amount), 2)       AS gross_revenue,
    ROUND(SUM(o.discount_amount), 2)    AS total_discounts,
    ROUND(SUM(oi.profit), 2)            AS total_profit,
    ROUND(AVG(o.total_amount), 2)       AS avg_order_value,
    ROUND(SUM(oi.profit)/NULLIF(SUM(o.total_amount),0)*100, 2) AS profit_margin_pct
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
WHERE o.status NOT IN ('Cancelled','Returned')
GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY month;

-- Product Performance
CREATE OR REPLACE VIEW vw_product_performance AS
SELECT
    p.product_id,
    p.product_name,
    c.category_name,
    p.brand,
    p.selling_price,
    p.cost_price,
    p.stock_quantity,
    p.rating,
    p.review_count,
    COALESCE(SUM(oi.quantity), 0)      AS units_sold,
    COALESCE(SUM(oi.line_total), 0)    AS total_revenue,
    COALESCE(SUM(oi.profit), 0)        AS total_profit,
    ROUND(COALESCE(SUM(oi.profit),0)/NULLIF(SUM(oi.line_total),1)*100, 2) AS margin_pct,
    CASE
        WHEN p.stock_quantity = 0              THEN 'Out of Stock'
        WHEN p.stock_quantity < p.reorder_level THEN 'Low Stock'
        ELSE 'In Stock'
    END AS stock_status
FROM products p
LEFT JOIN categories c  ON p.category_id = c.category_id
LEFT JOIN order_items oi ON p.product_id  = oi.product_id
LEFT JOIN orders o       ON oi.order_id   = o.order_id
    AND o.status NOT IN ('Cancelled','Returned')
GROUP BY p.product_id, p.product_name, c.category_name, p.brand,
         p.selling_price, p.cost_price, p.stock_quantity, p.rating,
         p.review_count;

-- Customer Segmentation
CREATE OR REPLACE VIEW vw_customer_segments AS
SELECT
    c.customer_id,
    c.customer_name,
    c.segment,
    c.city,
    c.state,
    c.registration_date,
    c.last_purchase_date,
    c.total_orders,
    c.total_spent,
    c.churn_probability,
    DATEDIFF(CURRENT_DATE, c.last_purchase_date) AS days_since_purchase,
    CASE
        WHEN DATEDIFF(CURRENT_DATE, c.last_purchase_date) > 180 THEN 'High Risk'
        WHEN DATEDIFF(CURRENT_DATE, c.last_purchase_date) > 90  THEN 'Medium Risk'
        WHEN DATEDIFF(CURRENT_DATE, c.last_purchase_date) > 30  THEN 'Low Risk'
        ELSE 'Active'
    END AS churn_risk_label
FROM customers c;

-- Category Sales Analysis
CREATE OR REPLACE VIEW vw_category_analysis AS
SELECT
    c.category_name,
    COUNT(DISTINCT p.product_id)        AS product_count,
    COALESCE(SUM(oi.quantity), 0)       AS units_sold,
    ROUND(COALESCE(SUM(oi.line_total), 0), 2) AS revenue,
    ROUND(COALESCE(SUM(oi.profit), 0),  2)    AS profit,
    ROUND(AVG(p.rating), 2)             AS avg_rating,
    ROUND(COALESCE(SUM(oi.profit),0)/NULLIF(SUM(oi.line_total),1)*100, 2) AS margin_pct
FROM categories c
LEFT JOIN products   p  ON c.category_id  = p.category_id
LEFT JOIN order_items oi ON p.product_id   = oi.product_id
LEFT JOIN orders o       ON oi.order_id    = o.order_id
    AND o.status NOT IN ('Cancelled','Returned')
GROUP BY c.category_name;

-- Indexes for performance
CREATE INDEX idx_orders_date        ON orders(order_date);
CREATE INDEX idx_orders_customer    ON orders(customer_id);
CREATE INDEX idx_orders_status      ON orders(status);
CREATE INDEX idx_items_order        ON order_items(order_id);
CREATE INDEX idx_items_product      ON order_items(product_id);
CREATE INDEX idx_products_category  ON products(category_id);
CREATE INDEX idx_customers_segment  ON customers(segment);
CREATE INDEX idx_customers_churn    ON customers(churn_probability);
