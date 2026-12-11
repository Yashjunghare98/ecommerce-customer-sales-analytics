"""Sales analytics queries (date-filtered).

Revenue = item prices on orders not 'canceled' or 'unavailable'.
The date filter applies to order_purchase_timestamp; the end date is inclusive.
"""
from app.core.cache import ttl_cache
from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.dashboard import VALID

DATE_FILTER = (
    "o.order_purchase_timestamp >= :start "
    "AND o.order_purchase_timestamp < :end_excl"
)
TRUNC = {"day": "day", "week": "week", "month": "month"}  # whitelist, never user text


def _params(start: date, end: date) -> dict:
    return {"start": start, "end_excl": end + timedelta(days=1)}


def _totals(db: Session, start: date, end: date) -> dict:
    row = db.execute(text(f"""
        SELECT COUNT(DISTINCT o.order_id)    AS orders,
               COALESCE(SUM(i.price), 0)     AS revenue
        FROM orders o
        JOIN order_items i ON i.order_id = o.order_id
        WHERE {VALID} AND {DATE_FILTER}
    """), _params(start, end)).one()
    orders, revenue = row.orders, float(row.revenue)
    return {
        "orders": orders,
        "revenue": round(revenue, 2),
        "avg_order_value": round(revenue / orders, 2) if orders else 0.0,
    }


MIN_COMPARABLE_ORDERS = 500


def _growth(current: float, previous: float, prev_orders: int):
    if not previous or prev_orders < MIN_COMPARABLE_ORDERS:
        return None
    return round(100.0 * (current - previous) / previous, 2)

@ttl_cache()
def get_summary(db: Session, start: date, end: date) -> dict:
    cur = _totals(db, start, end)
    days = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)
    prev = _totals(db, prev_start, prev_end)
    prev_orders = prev["orders"]
    return {
        "start": start.isoformat(), "end": end.isoformat(),
        "previous_start": prev_start.isoformat(), "previous_end": prev_end.isoformat(),
        **cur,
        "previous": prev,
        "revenue_growth_pct": _growth(cur["revenue"], prev["revenue"], prev_orders),
        "orders_growth_pct": _growth(cur["orders"], prev["orders"], prev_orders),
        "aov_growth_pct": _growth(cur["avg_order_value"], prev["avg_order_value"], prev_orders),
    }

@ttl_cache()
def get_trend(db: Session, start: date, end: date, granularity: str) -> list[dict]:
    unit = TRUNC[granularity]
    rows = db.execute(text(f"""
        SELECT date_trunc('{unit}', o.order_purchase_timestamp)::date AS period,
               COUNT(DISTINCT o.order_id) AS orders,
               SUM(i.price)               AS revenue
        FROM orders o
        JOIN order_items i ON i.order_id = o.order_id
        WHERE {VALID} AND {DATE_FILTER}
        GROUP BY 1
        ORDER BY 1
    """), _params(start, end)).all()
    return [
        {"period": r.period.isoformat(), "orders": r.orders,
         "revenue": round(float(r.revenue), 2),
         "avg_order_value": round(float(r.revenue) / r.orders, 2)}
        for r in rows
    ]

@ttl_cache()
def get_payment_methods(db: Session, start: date, end: date) -> list[dict]:
    rows = db.execute(text(f"""
        SELECT p.payment_type,
               COUNT(*)              AS payments,
               SUM(p.payment_value)  AS total_value
        FROM order_payments p
        JOIN orders o ON o.order_id = p.order_id
        WHERE {VALID} AND {DATE_FILTER}
        GROUP BY p.payment_type
        ORDER BY total_value DESC
    """), _params(start, end)).all()
    grand = sum(float(r.total_value) for r in rows) or 1.0
    return [
        {"payment_type": r.payment_type, "payments": r.payments,
         "total_value": round(float(r.total_value), 2),
         "pct_value": round(100.0 * float(r.total_value) / grand, 2)}
        for r in rows
    ]

@ttl_cache()
def get_category_sales(db: Session, start: date, end: date, limit: int) -> list[dict]:
    rows = db.execute(text(f"""
        SELECT p.product_category_name_english AS category,
               COUNT(*)               AS items_sold,
               SUM(i.price)           AS revenue
        FROM order_items i
        JOIN orders o   ON o.order_id = i.order_id
        JOIN products p ON p.product_id = i.product_id
        WHERE {VALID} AND {DATE_FILTER}
        GROUP BY p.product_category_name_english
        ORDER BY revenue DESC
        LIMIT :limit
    """), {**_params(start, end), "limit": limit}).all()
    return [{"category": r.category, "items_sold": r.items_sold,
             "revenue": round(float(r.revenue), 2)} for r in rows]