USE ecommerce_db;

-- Each purchased session is one order (order_id = session_id).
CREATE OR REPLACE VIEW orders AS
SELECT session_id AS order_id, customer_id, visit_date AS order_date, product_id, category_code,
       payment_code, location_code, unit_price, quantity, discount_percent, discount_amount, revenue,
       device_type, user_type, marketing_channel, visit_season
FROM sessions
WHERE purchased = 1;

CREATE OR REPLACE VIEW customer_summary AS
SELECT c.customer_id,
       COUNT(o.order_id) AS orders,
       COALESCE(SUM(o.revenue), 0) AS revenue,
       CASE WHEN COUNT(o.order_id) = 0 THEN 'No purchase'
            WHEN COUNT(o.order_id) = 1 THEN 'One-time buyer'
            WHEN COUNT(o.order_id) <= 3 THEN 'Repeat buyer'
            ELSE 'Loyal buyer' END AS segment
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id;

CREATE OR REPLACE VIEW monthly_revenue AS
SELECT DATE_FORMAT(order_date, '%Y-%m') AS month, COUNT(*) AS orders, ROUND(SUM(revenue), 2) AS revenue
FROM orders
GROUP BY DATE_FORMAT(order_date, '%Y-%m');
