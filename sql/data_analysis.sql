-- Analysis queries (MySQL 8.0+). Each block starts with a "-- Qnn: title" marker line.
USE ecommerce_db;

-- Q01: Total Revenue
SELECT ROUND(SUM(revenue), 2) AS total_revenue FROM orders;

-- Q02: Total Orders
SELECT COUNT(*) AS total_orders FROM orders;

-- Q03: Total Customers (all customers, and customers who bought)
SELECT (SELECT COUNT(*) FROM customers) AS total_customers,
       (SELECT COUNT(DISTINCT customer_id) FROM orders) AS buying_customers;

-- Q04: Average Order Value
SELECT ROUND(SUM(revenue) / COUNT(*), 2) AS average_order_value FROM orders;

-- Q05: Monthly Revenue
SELECT DATE_FORMAT(order_date, '%Y-%m') AS month, COUNT(*) AS orders, ROUND(SUM(revenue), 2) AS revenue
FROM orders
GROUP BY DATE_FORMAT(order_date, '%Y-%m')
ORDER BY month;

-- Q06: Month-over-Month Growth (CTE + LAG window function)
WITH monthly AS (
    SELECT DATE_FORMAT(order_date, '%Y-%m') AS month, SUM(revenue) AS revenue
    FROM orders
    GROUP BY DATE_FORMAT(order_date, '%Y-%m')
)
SELECT month,
       ROUND(revenue, 2) AS revenue,
       ROUND(LAG(revenue) OVER (ORDER BY month), 2) AS prev_month_revenue,
       ROUND((revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0
             / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 2) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- Q07: Top 10 Customers by revenue (JOIN + RANK window function)
SELECT c.customer_id,
       COUNT(*) AS orders,
       ROUND(SUM(o.revenue), 2) AS revenue,
       ROUND(AVG(o.revenue), 2) AS avg_order_value,
       RANK() OVER (ORDER BY SUM(o.revenue) DESC) AS revenue_rank
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
GROUP BY c.customer_id
ORDER BY revenue DESC, c.customer_id
LIMIT 10;

-- Q08: Best-Selling Products (by units, with revenue)
SELECT p.product_id,
       SUM(o.quantity) AS units_sold,
       COUNT(*) AS orders,
       ROUND(SUM(o.revenue), 2) AS revenue
FROM orders o
JOIN products p ON p.product_id = o.product_id
GROUP BY p.product_id
ORDER BY units_sold DESC, p.product_id
LIMIT 10;

-- Q09: Category Performance (JOIN + scalar subqueries for share and conversion)
SELECT cat.category_label,
       COUNT(*) AS orders,
       SUM(o.quantity) AS units,
       ROUND(SUM(o.revenue), 2) AS revenue,
       ROUND(AVG(o.revenue), 2) AS avg_order_value,
       ROUND(SUM(o.revenue) * 100.0 / (SELECT SUM(revenue) FROM orders), 2) AS revenue_share_pct,
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM sessions s WHERE s.category_code = cat.category_code), 2) AS conversion_rate_pct
FROM orders o
JOIN categories cat ON cat.category_code = o.category_code
GROUP BY cat.category_code, cat.category_label
ORDER BY revenue DESC;

-- Q10: Repeat Customers
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS orders, SUM(revenue) AS revenue
    FROM orders
    GROUP BY customer_id
)
SELECT COUNT(*) AS buying_customers,
       SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
       ROUND(SUM(CASE WHEN orders >= 2 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS repeat_rate_pct,
       ROUND(SUM(CASE WHEN orders >= 2 THEN revenue ELSE 0 END) * 100.0 / SUM(revenue), 2) AS repeat_revenue_share_pct
FROM per_customer;

-- Q11: Customer Purchase Frequency (distribution of orders per buying customer)
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS orders FROM orders GROUP BY customer_id
)
SELECT orders AS orders_per_customer,
       COUNT(*) AS customers,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_buyers
FROM per_customer
GROUP BY orders
ORDER BY orders;

-- Q12: Payment Method Analysis
SELECT pm.payment_label,
       COUNT(*) AS orders,
       ROUND(SUM(o.revenue), 2) AS revenue,
       ROUND(AVG(o.revenue), 2) AS avg_order_value,
       ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS order_share_pct
FROM orders o
JOIN payment_methods pm ON pm.payment_code = o.payment_code
GROUP BY pm.payment_code, pm.payment_label
ORDER BY revenue DESC;

-- Q13: Location-wise Revenue (top 15 with cumulative share)
WITH by_location AS (
    SELECT l.location_label, COUNT(*) AS orders, SUM(o.revenue) AS revenue
    FROM orders o
    JOIN locations l ON l.location_code = o.location_code
    GROUP BY l.location_code, l.location_label
)
SELECT location_label, orders, ROUND(revenue, 2) AS revenue,
       ROUND(SUM(revenue) OVER (ORDER BY revenue DESC, location_label) * 100.0
             / SUM(revenue) OVER (), 2) AS cumulative_share_pct
FROM by_location
ORDER BY revenue DESC, location_label
LIMIT 15;

-- Q14: Conversion Rate (overall)
SELECT COUNT(*) AS sessions,
       SUM(purchased) AS orders,
       ROUND(SUM(purchased) * 100.0 / COUNT(*), 2) AS conversion_rate_pct,
       ROUND(SUM(cart_abandoned) * 100.0 / NULLIF(SUM(added_to_cart), 0), 2) AS cart_abandonment_rate_pct
FROM sessions;

-- Q15: Customer Segmentation (CASE WHEN on purchase frequency, includes non-buyers)
WITH per_customer AS (
    SELECT c.customer_id, COUNT(o.order_id) AS orders, COALESCE(SUM(o.revenue), 0) AS revenue
    FROM customers c
    LEFT JOIN orders o ON o.customer_id = c.customer_id
    GROUP BY c.customer_id
),
segmented AS (
    SELECT customer_id, orders, revenue,
           CASE WHEN orders = 0 THEN 'No purchase'
                WHEN orders = 1 THEN 'One-time buyer'
                WHEN orders <= 3 THEN 'Repeat buyer'
                ELSE 'Loyal buyer' END AS segment
    FROM per_customer
)
SELECT segment, COUNT(*) AS customers, SUM(orders) AS orders, ROUND(SUM(revenue), 2) AS revenue,
       ROUND(SUM(revenue) * 100.0 / (SELECT SUM(revenue) FROM per_customer), 2) AS revenue_share_pct
FROM segmented
GROUP BY segment
ORDER BY CASE segment WHEN 'No purchase' THEN 1 WHEN 'One-time buyer' THEN 2 WHEN 'Repeat buyer' THEN 3 ELSE 4 END;

-- Q16: Monthly Conversion Rate
SELECT DATE_FORMAT(visit_date, '%Y-%m') AS month, COUNT(*) AS sessions, SUM(purchased) AS orders,
       ROUND(SUM(purchased) * 100.0 / COUNT(*), 2) AS conversion_rate_pct
FROM sessions
GROUP BY DATE_FORMAT(visit_date, '%Y-%m')
ORDER BY month;
