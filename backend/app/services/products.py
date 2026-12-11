"""Product analytics queries. Uses the same revenue filter as the dashboard."""
from app.core.cache import ttl_cache
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.dashboard import VALID

# One review per order: keep the most recently answered one
LATEST_REVIEWS = """
    latest_reviews AS (
        SELECT DISTINCT ON (order_id) order_id, review_score
        FROM order_reviews
        ORDER BY order_id, review_answer_timestamp DESC, review_id
    )
"""

@ttl_cache()
def get_top_products(db: Session, limit: int = 10) -> list[dict]:
    rows = db.execute(text(f"""
        SELECT i.product_id,
               COALESCE(p.product_category_name_english, 'unknown') AS category,
               COUNT(*)                   AS items_sold,
               COUNT(DISTINCT o.order_id) AS orders,
               ROUND(SUM(i.price), 2)     AS revenue
        FROM order_items i
        JOIN orders o   ON o.order_id = i.order_id
        JOIN products p ON p.product_id = i.product_id
        WHERE {VALID}
        GROUP BY i.product_id, p.product_category_name_english
        ORDER BY revenue DESC, i.product_id
        LIMIT :limit
    """), {"limit": limit}).all()
    return [
        {"product_id": r.product_id.strip(), "category": r.category,
         "items_sold": r.items_sold, "orders": r.orders, "revenue": float(r.revenue)}
        for r in rows
    ]

@ttl_cache()
def get_category_performance(db: Session) -> list[dict]:
    # Reviews are averaged per order, so multi-item orders don't count twice
    rows = db.execute(text(f"""
        WITH {LATEST_REVIEWS},
        items AS (
            SELECT COALESCE(p.product_category_name_english, 'unknown') AS category,
                   o.order_id, i.price
            FROM order_items i
            JOIN orders o   ON o.order_id = i.order_id
            JOIN products p ON p.product_id = i.product_id
            WHERE {VALID}
        ),
        sales AS (
            SELECT category,
                   COUNT(*)                 AS items_sold,
                   COUNT(DISTINCT order_id) AS orders,
                   ROUND(SUM(price), 2)     AS revenue,
                   ROUND(AVG(price), 2)     AS avg_price
            FROM items
            GROUP BY category
        ),
        ratings AS (
            SELECT x.category, ROUND(AVG(r.review_score), 2) AS avg_review
            FROM (SELECT DISTINCT category, order_id FROM items) x
            JOIN latest_reviews r ON r.order_id = x.order_id
            GROUP BY x.category
        )
        SELECT s.*, t.avg_review
        FROM sales s
        LEFT JOIN ratings t ON t.category = s.category
        ORDER BY s.revenue DESC
    """)).all()
    return [
        {"category": r.category, "items_sold": r.items_sold, "orders": r.orders,
         "revenue": float(r.revenue), "avg_price": float(r.avg_price),
         "avg_review": float(r.avg_review) if r.avg_review is not None else None}
        for r in rows
    ]

@ttl_cache()
def get_review_distribution(db: Session) -> list[dict]:
    # All order statuses: this describes reviews, not revenue
    rows = db.execute(text(f"""
        WITH {LATEST_REVIEWS}
        SELECT review_score AS score,
               COUNT(*)     AS orders,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
        FROM latest_reviews
        GROUP BY review_score
        ORDER BY review_score
    """)).all()
    return [{"score": r.score, "orders": r.orders, "pct": float(r.pct)} for r in rows]

@ttl_cache()
def get_low_performers(db: Session, limit: int = 10, min_orders: int = 20) -> list[dict]:
    # "Low performer" = lowest average review among products with enough reviewed orders
    rows = db.execute(text(f"""
        WITH {LATEST_REVIEWS},
        product_orders AS (
            SELECT i.product_id, o.order_id, SUM(i.price) AS value
            FROM order_items i
            JOIN orders o ON o.order_id = i.order_id
            WHERE {VALID}
            GROUP BY i.product_id, o.order_id
        )
        SELECT po.product_id,
               COALESCE(p.product_category_name_english, 'unknown') AS category,
               COUNT(*)                      AS reviewed_orders,
               ROUND(AVG(r.review_score), 2) AS avg_review,
               ROUND(SUM(po.value), 2)       AS revenue
        FROM product_orders po
        JOIN latest_reviews r ON r.order_id = po.order_id
        JOIN products p       ON p.product_id = po.product_id
        GROUP BY po.product_id, p.product_category_name_english
        HAVING COUNT(*) >= :min_orders
        ORDER BY avg_review, reviewed_orders DESC, po.product_id
        LIMIT :limit
    """), {"limit": limit, "min_orders": min_orders}).all()
    return [
        {"product_id": r.product_id.strip(), "category": r.category,
         "reviewed_orders": r.reviewed_orders, "avg_review": float(r.avg_review),
         "revenue": float(r.revenue)}
        for r in rows
    ]