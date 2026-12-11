"""Regional analytics queries. Uses the same VALID revenue filter as the dashboard."""
from app.core.cache import ttl_cache
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.dashboard import VALID

@ttl_cache()
def get_state_performance(db: Session) -> list[dict]:
    """State-level revenue, orders, unique customers, AOV, delivery metrics, and average coordinates."""
    rows = db.execute(text(f"""
        WITH valid_orders AS (
            SELECT o.order_id,
                   c.customer_unique_id,
                   TRIM(c.state) AS state,
                   c.zip_code_prefix,
                   o.delivery_days,
                   o.is_late
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE {VALID}
        ),
        order_rev AS (
            SELECT order_id, SUM(price) AS revenue
            FROM order_items
            GROUP BY order_id
        ),
        state_stats AS (
            SELECT vo.state,
                   COUNT(DISTINCT vo.order_id)           AS orders,
                   COUNT(DISTINCT vo.customer_unique_id) AS customers,
                   ROUND(COALESCE(SUM(r.revenue), 0), 2) AS revenue,
                   ROUND(
                       COALESCE(SUM(r.revenue), 0) / NULLIF(COUNT(DISTINCT vo.order_id), 0),
                       2
                   ) AS avg_order_value,
                   ROUND(AVG(vo.delivery_days), 2)       AS avg_delivery_days,
                   ROUND(
                       100.0 * COUNT(*) FILTER (WHERE vo.is_late IS TRUE)
                       / NULLIF(COUNT(vo.delivery_days), 0),
                       2
                   ) AS late_delivery_pct,
                   COUNT(DISTINCT vo.customer_unique_id) FILTER (
                       WHERE g.lat IS NULL OR g.lng IS NULL
                   ) AS missing_geo_customers
            FROM valid_orders vo
            LEFT JOIN order_rev r ON r.order_id = vo.order_id
            LEFT JOIN geolocation g ON g.zip_code_prefix = vo.zip_code_prefix
            GROUP BY vo.state
        ),
        state_coords AS (
            SELECT TRIM(state) AS state,
                   ROUND(AVG(lat)::numeric, 4) AS lat,
                   ROUND(AVG(lng)::numeric, 4) AS lng
            FROM geolocation
            WHERE lat IS NOT NULL AND lng IS NOT NULL
            GROUP BY TRIM(state)
        )
        SELECT s.*,
               ROUND(100.0 * s.revenue / NULLIF(SUM(s.revenue) OVER (), 0), 2) AS revenue_share_pct,
               sc.lat,
               sc.lng
        FROM state_stats s
        LEFT JOIN state_coords sc ON sc.state = s.state
        ORDER BY s.revenue DESC
    """)).all()

    return [
        {
            "state": r.state,
            "orders": r.orders,
            "customers": r.customers,
            "revenue": float(r.revenue),
            "revenue_share_pct": float(r.revenue_share_pct or 0),
            "avg_order_value": float(r.avg_order_value or 0),
            "avg_delivery_days": float(r.avg_delivery_days) if r.avg_delivery_days is not None else None,
            "late_delivery_pct": float(r.late_delivery_pct or 0),
            "missing_geo_customers": r.missing_geo_customers,
            "lat": float(r.lat) if r.lat is not None else None,
            "lng": float(r.lng) if r.lng is not None else None,
        }
        for r in rows
    ]

@ttl_cache()
def get_top_cities(db: Session, state: str | None = None, limit: int = 15) -> list[dict]:
    """City-wise customers, orders, and revenue (optionally filtered by 2-letter state code)."""
    state_filter = "AND TRIM(c.state) = :state" if state else ""
    params: dict = {"limit": limit}
    if state:
        params["state"] = state.strip().upper()

    rows = db.execute(text(f"""
        WITH valid_orders AS (
            SELECT o.order_id,
                   c.customer_unique_id,
                   INITCAP(TRIM(c.city)) AS city,
                   TRIM(c.state) AS state
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE {VALID} {state_filter}
        ),
        order_rev AS (
            SELECT order_id, SUM(price) AS revenue
            FROM order_items
            GROUP BY order_id
        )
        SELECT vo.city,
               vo.state,
               COUNT(DISTINCT vo.customer_unique_id) AS customers,
               COUNT(DISTINCT vo.order_id)           AS orders,
               ROUND(COALESCE(SUM(r.revenue), 0), 2) AS revenue
        FROM valid_orders vo
        LEFT JOIN order_rev r ON r.order_id = vo.order_id
        GROUP BY vo.city, vo.state
        ORDER BY revenue DESC, customers DESC
        LIMIT :limit
    """), params).all()

    return [
        {
            "city": r.city,
            "state": r.state,
            "customers": r.customers,
            "orders": r.orders,
            "revenue": float(r.revenue),
        }
        for r in rows
    ]

@ttl_cache()
def get_geo_coverage(db: Session) -> dict:
    """Counts customer records and unique customers missing zip coordinates in geolocation."""
    row = db.execute(text("""
        SELECT COUNT(*) AS total_customer_records,
               COUNT(*) FILTER (
                   WHERE g.zip_code_prefix IS NULL OR g.lat IS NULL OR g.lng IS NULL
               ) AS missing_geo_records,
               COUNT(DISTINCT c.customer_unique_id) AS total_unique_customers,
               COUNT(DISTINCT c.customer_unique_id) FILTER (
                   WHERE g.zip_code_prefix IS NULL OR g.lat IS NULL OR g.lng IS NULL
               ) AS missing_geo_unique_customers
        FROM customers c
        LEFT JOIN geolocation g ON g.zip_code_prefix = c.zip_code_prefix
    """)).one()

    return {
        "total_customer_records": row.total_customer_records,
        "missing_geo_records": row.missing_geo_records,
        "total_unique_customers": row.total_unique_customers,
        "missing_geo_unique_customers": row.missing_geo_unique_customers,
    }