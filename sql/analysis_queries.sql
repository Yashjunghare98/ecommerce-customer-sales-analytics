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

-- Q7. RFM building blocks: recency, frequency, monetary per real person
WITH base AS (
    SELECT c.customer_unique_id,
           MAX(o.order_purchase_timestamp)::date AS last_purchase,
           COUNT(DISTINCT o.order_id)            AS frequency,
           SUM(i.price)                          AS monetary
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    JOIN customers c   ON c.customer_id = o.customer_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY c.customer_unique_id
),
scored AS (
    SELECT *,
           (SELECT MAX(order_purchase_timestamp)::date + 1 FROM orders) - last_purchase AS recency_days,
           NTILE(5) OVER (ORDER BY last_purchase) AS r_score
    FROM base
)
SELECT r_score,
       COUNT(*)                    AS customers,
       ROUND(AVG(recency_days), 0) AS avg_recency_days,
       ROUND(AVG(frequency), 2)    AS avg_frequency,
       ROUND(AVG(monetary), 2)     AS avg_monetary
FROM scored
GROUP BY r_score
ORDER BY r_score DESC;

-- Q8. Revenue by customer state (top 10)
SELECT c.state,
       COUNT(DISTINCT o.order_id) AS orders,
       ROUND(SUM(i.price), 2)     AS revenue
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
JOIN customers c   ON c.customer_id = o.customer_id
WHERE o.order_status NOT IN ('canceled', 'unavailable')
GROUP BY c.state
ORDER BY revenue DESC
LIMIT 10;

-- Q9. Payment method analysis
SELECT payment_type,
       COUNT(*)                     AS payments,
       ROUND(SUM(payment_value), 2) AS total_value,
       ROUND(100.0 * SUM(payment_value) / SUM(SUM(payment_value)) OVER (), 2) AS pct_value
FROM order_payments
GROUP BY payment_type
ORDER BY total_value DESC;

-- Q10. Delivery performance (delivered orders that have a delivery date)
SELECT COUNT(*)                            AS delivered_orders,
       ROUND(AVG(delivery_days), 2)        AS avg_delivery_days,
       ROUND(100.0 * AVG(is_late::int), 2) AS pct_late
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL;