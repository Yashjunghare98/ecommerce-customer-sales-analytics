"""Dashboard queries. Every query is one we verified in pgAdmin.

Revenue definition: sum of item prices on orders that are not
'canceled' or 'unavailable'. Freight is excluded.
"""
from sqlalchemy import text
from sqlalchemy.orm import Session

VALID = "o.order_status NOT IN ('canceled', 'unavailable')"


def get_kpis(db: Session) -> dict:
    row = db.execute(text(f"""
        SELECT COUNT(DISTINCT o.order_id)                          AS total_orders,
               ROUND(SUM(i.price), 2)                              AS total_revenue,
               ROUND(SUM(i.price) / COUNT(DISTINCT o.order_id), 2) AS avg_order_value,
               COUNT(DISTINCT c.customer_unique_id)                AS unique_customers
        FROM orders o
        JOIN order_items i ON i.order_id = o.order_id
        JOIN customers c   ON c.customer_id = o.customer_id
        WHERE {VALID}
    """)).one()

    repeat = db.execute(text(f"""
        WITH purchases AS (
            SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS orders
            FROM orders o
            JOIN order_items i ON i.order_id = o.order_id
            JOIN customers c   ON c.customer_id = o.customer_id
            WHERE {VALID}
            GROUP BY c.customer_unique_id
        )
        SELECT COUNT(*) FILTER (WHERE orders > 1) AS returning_customers,
               COUNT(*)                           AS customers
        FROM purchases
    """)).one()

    delivery = db.execute(text("""
        SELECT ROUND(AVG(delivery_days), 2)        AS avg_delivery_days,
               ROUND(100.0 * AVG(is_late::int), 2) AS pct_late
        FROM orders
        WHERE order_status = 'delivered'
          AND order_delivered_customer_date IS NOT NULL
    """)).one()

    return {
        "total_orders": row.total_orders,
        "total_revenue": float(row.total_revenue),
        "avg_order_value": float(row.avg_order_value),
        "unique_customers": row.unique_customers,
        "returning_customers": repeat.returning_customers,
        "returning_customer_rate": round(100.0 * repeat.returning_customers / repeat.customers, 2),
        "avg_delivery_days": float(delivery.avg_delivery_days),
        "pct_late": float(delivery.pct_late),
        "currency": "BRL",
    }


def get_monthly_revenue(db: Session) -> list[dict]:
    rows = db.execute(text(f"""
        SELECT purchase_month,
               COUNT(DISTINCT o.order_id) AS orders,
               ROUND(SUM(i.price), 2)     AS revenue
        FROM orders o
        JOIN order_items i ON i.order_id = o.order_id
        WHERE {VALID}
        GROUP BY purchase_month
        ORDER BY purchase_month
    """)).all()
    return [
        {
            "month": r.purchase_month.isoformat(),
            "orders": r.orders,
            "revenue": float(r.revenue),
            # Sparse start (2016) and partial end (2018-09) must not be read as trends
            "is_full_month": "2017-01-01" <= r.purchase_month.isoformat() <= "2018-08-01",
        }
        for r in rows
    ]


def get_category_revenue(db: Session, limit: int = 10) -> list[dict]:
    rows = db.execute(text(f"""
        SELECT p.product_category_name_english AS category,
               COUNT(*)                        AS items_sold,
               ROUND(SUM(i.price), 2)          AS revenue
        FROM order_items i
        JOIN orders o   ON o.order_id = i.order_id
        JOIN products p ON p.product_id = i.product_id
        WHERE {VALID}
        GROUP BY p.product_category_name_english
        ORDER BY revenue DESC
        LIMIT :limit
    """), {"limit": limit}).all()
    return [{"category": r.category, "items_sold": r.items_sold, "revenue": float(r.revenue)} for r in rows]


def get_order_status(db: Session) -> list[dict]:
    rows = db.execute(text("""
        SELECT order_status AS status,
               COUNT(*)     AS orders,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
        FROM orders
        GROUP BY order_status
        ORDER BY orders DESC
    """)).all()
    return [{"status": r.status, "orders": r.orders, "pct": float(r.pct)} for r in rows]


def get_recent_orders(db: Session, limit: int = 10) -> list[dict]:
    rows = db.execute(text("""
        SELECT o.order_id, o.order_status, o.order_purchase_timestamp,
               COALESCE(SUM(i.price), 0) AS order_value
        FROM orders o
        LEFT JOIN order_items i ON i.order_id = o.order_id
        GROUP BY o.order_id, o.order_status, o.order_purchase_timestamp
        ORDER BY o.order_purchase_timestamp DESC
        LIMIT :limit
    """), {"limit": limit}).all()
    return [
        {"order_id": r.order_id.strip(), "status": r.order_status,
         "purchased_at": r.order_purchase_timestamp.isoformat(),
         "order_value": float(r.order_value)}
        for r in rows
    ]