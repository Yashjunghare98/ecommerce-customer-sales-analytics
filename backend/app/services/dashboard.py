"""Dashboard queries. Every query is verified in pgAdmin.

Revenue definition: sum of item prices on orders that are not
'canceled' or 'unavailable'. Freight is excluded.
"""
from app.core.cache import ttl_cache
from sqlalchemy import text
from sqlalchemy.orm import Session

VALID = "o.order_status NOT IN ('canceled', 'unavailable')"

@ttl_cache()
def get_kpis(db: Session) -> dict:
    row = db.execute(text(f"""
        WITH valid_line_items AS (
            SELECT o.order_id,
                   c.customer_unique_id,
                   i.price
            FROM orders o
            JOIN order_items i ON i.order_id = o.order_id
            JOIN customers c   ON c.customer_id = o.customer_id
            WHERE {VALID}
        ),
        purchases AS (
            SELECT customer_unique_id,
                   COUNT(DISTINCT order_id) AS orders,
                   SUM(price)               AS spend
            FROM valid_line_items
            GROUP BY customer_unique_id
        ),
        delivery AS (
            SELECT ROUND(AVG(delivery_days), 2)        AS avg_delivery_days,
                   ROUND(100.0 * AVG(is_late::int), 2) AS pct_late
            FROM orders
            WHERE order_status = 'delivered'
              AND order_delivered_customer_date IS NOT NULL
        )
        SELECT (SELECT COALESCE(SUM(orders), 0) FROM purchases)            AS total_orders,
               (SELECT ROUND(COALESCE(SUM(spend), 0), 2) FROM purchases) AS total_revenue,
               (SELECT COUNT(*) FROM purchases)                          AS unique_customers,
               (SELECT COUNT(*) FILTER (WHERE orders > 1) FROM purchases) AS returning_customers,
               d.avg_delivery_days,
               d.pct_late
        FROM delivery d
    """)).one()

    total_orders = int(row.total_orders)
    total_revenue = float(row.total_revenue)
    unique_customers = int(row.unique_customers)
    returning_customers = int(row.returning_customers)

    return {
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "avg_order_value": round(total_revenue / total_orders, 2) if total_orders else 0.0,
        "unique_customers": unique_customers,
        "returning_customers": returning_customers,
        "returning_customer_rate": round(100.0 * returning_customers / unique_customers, 2) if unique_customers else 0.0,
        "avg_delivery_days": float(row.avg_delivery_days),
        "pct_late": float(row.pct_late),
        "currency": "BRL",
    }

@ttl_cache()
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
            "is_full_month": "2017-01-01" <= r.purchase_month.isoformat() <= "2018-08-01",
        }
        for r in rows
    ]

@ttl_cache()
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

@ttl_cache()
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
        WITH latest AS (
            SELECT order_id, order_status, order_purchase_timestamp
            FROM orders
            ORDER BY order_purchase_timestamp DESC
            LIMIT :limit
        )
        SELECT l.order_id, l.order_status, l.order_purchase_timestamp,
               COALESCE(SUM(i.price), 0) AS order_value
        FROM latest l
        LEFT JOIN order_items i ON i.order_id = l.order_id
        GROUP BY l.order_id, l.order_status, l.order_purchase_timestamp
        ORDER BY l.order_purchase_timestamp DESC
    """), {"limit": limit}).all()
    return [
        {
            "order_id": r.order_id.strip(),
            "status": r.order_status,
            "purchased_at": r.order_purchase_timestamp.isoformat(),
            "order_value": float(r.order_value),
        }
        for r in rows
    ]