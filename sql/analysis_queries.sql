-- ============================================================
-- ShopInsight analytical queries (PostgreSQL)
-- ============================================================

-- Q1. Why do 775 orders have no items? Break down by status.
SELECT o.order_status,
       COUNT(*) AS orders_without_items
FROM orders o
LEFT JOIN order_items i ON i.order_id = o.order_id
WHERE i.order_id IS NULL
GROUP BY o.order_status
ORDER BY orders_without_items DESC;

-- Q2. Order status distribution (all orders)
SELECT order_status,
       COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM orders
GROUP BY order_status
ORDER BY orders DESC;

-- Q3. Monthly revenue (item price only, excluding freight), non-cancelled orders
SELECT purchase_month,
       COUNT(DISTINCT o.order_id) AS orders,
       ROUND(SUM(i.price), 2)     AS revenue
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY purchase_month
ORDER BY purchase_month;

-- Q4. Executive KPIs (non-cancelled, non-unavailable orders)
SELECT COUNT(DISTINCT o.order_id)                           AS total_orders,
       ROUND(SUM(i.price), 2)                               AS total_revenue,
       ROUND(SUM(i.price) / COUNT(DISTINCT o.order_id), 2)  AS avg_order_value,
       COUNT(DISTINCT c.customer_unique_id)                 AS unique_customers
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
JOIN customers c   ON c.customer_id = o.customer_id
WHERE o.order_status NOT IN ('canceled', 'unavailable');

-- Q5. Repeat purchase analysis (by real person; only orders with items)
WITH purchases AS (
    SELECT c.customer_unique_id,
           COUNT(DISTINCT o.order_id) AS orders
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    JOIN customers c   ON c.customer_id = o.customer_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY c.customer_unique_id
)
SELECT CASE WHEN orders = 1 THEN '1 order'
            WHEN orders = 2 THEN '2 orders'
            ELSE '3+ orders' END AS segment,
       COUNT(*) AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM purchases
GROUP BY 1
ORDER BY 1;

-- Q6. Top 10 categories by revenue
SELECT p.product_category_name_english AS category,
       COUNT(*)                        AS items_sold,
       ROUND(SUM(i.price), 2)          AS revenue,
       RANK() OVER (ORDER BY SUM(i.price) DESC) AS revenue_rank
FROM order_items i
JOIN orders o   ON o.order_id = i.order_id
JOIN products p ON p.product_id = i.product_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY p.product_category_name_english
ORDER BY revenue DESC
LIMIT 10;