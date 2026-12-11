"""Orders management queries (parameterised SQL only)."""
import math
from datetime import date
from sqlalchemy import text
from sqlalchemy.orm import Session


def list_orders(
    db: Session,
    q: str | None = None,
    status: str | None = None,
    state: str | None = None,
    payment_type: str | None = None,
    late_only: bool = False,
    start: date | None = None,
    end: date | None = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    conditions: list[str] = []
    params: dict = {}

    if q and q.strip():
        conditions.append(
            "(o.order_id ILIKE :q OR c.customer_unique_id ILIKE :q OR c.city ILIKE :q)"
        )
        params["q"] = f"%{q.strip()}%"

    if status and status.strip():
        conditions.append("o.order_status = :status")
        params["status"] = status.strip().lower()

    if state and state.strip():
        conditions.append("TRIM(c.state) = :state")
        params["state"] = state.strip().upper()

    if payment_type and payment_type.strip():
        conditions.append(
            "EXISTS (SELECT 1 FROM order_payments op WHERE op.order_id = o.order_id AND op.payment_type = :payment_type)"
        )
        params["payment_type"] = payment_type.strip().lower()

    if late_only:
        conditions.append("o.is_late IS TRUE")

    if start:
        conditions.append("o.order_purchase_timestamp >= :start_ts")
        params["start_ts"] = str(start)

    if end:
        conditions.append("o.order_purchase_timestamp < (:end_ts::date + INTERVAL '1 day')")
        params["end_ts"] = str(end)

    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    total = db.execute(
        text(f"""
            SELECT COUNT(*)
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            {where_sql}
        """),
        params,
    ).scalar_one()

    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size
    params["limit"] = page_size
    params["offset"] = offset

    rows = db.execute(
        text(f"""
            WITH page_orders AS (
                SELECT o.order_id,
                       o.order_status,
                       o.order_purchase_timestamp,
                       o.order_delivered_customer_date,
                       o.order_estimated_delivery_date,
                       o.delivery_days,
                       o.is_late,
                       c.customer_unique_id,
                       INITCAP(TRIM(c.city)) AS city,
                       TRIM(c.state) AS state
                FROM orders o
                JOIN customers c ON c.customer_id = o.customer_id
                {where_sql}
                ORDER BY o.order_purchase_timestamp DESC, o.order_id
                LIMIT :limit OFFSET :offset
            ),
            item_agg AS (
                SELECT order_id,
                       COUNT(*) AS item_count,
                       ROUND(SUM(price), 2) AS items_price,
                       ROUND(SUM(freight_value), 2) AS freight_total
                FROM order_items
                WHERE order_id IN (SELECT order_id FROM page_orders)
                GROUP BY order_id
            ),
            pay_agg AS (
                SELECT order_id,
                       ROUND(SUM(payment_value), 2) AS payment_total,
                       STRING_AGG(DISTINCT payment_type, ', ' ORDER BY payment_type) AS payment_types
                FROM order_payments
                WHERE order_id IN (SELECT order_id FROM page_orders)
                GROUP BY order_id
            )
            SELECT po.*,
                   COALESCE(ia.item_count, 0) AS item_count,
                   COALESCE(ia.items_price, 0) AS items_price,
                   COALESCE(ia.freight_total, 0) AS freight_total,
                   COALESCE(pa.payment_total, 0) AS payment_total,
                   COALESCE(pa.payment_types, '-') AS payment_types
            FROM page_orders po
            LEFT JOIN item_agg ia ON ia.order_id = po.order_id
            LEFT JOIN pay_agg pa ON pa.order_id = po.order_id
            ORDER BY po.order_purchase_timestamp DESC, po.order_id
        """),
        params,
    ).all()

    items = [
        {
            "order_id": r.order_id.strip(),
            "order_status": r.order_status,
            "purchase_timestamp": r.order_purchase_timestamp.isoformat() if r.order_purchase_timestamp else None,
            "delivered_date": r.order_delivered_customer_date.isoformat() if r.order_delivered_customer_date else None,
            "estimated_date": r.order_estimated_delivery_date.isoformat() if r.order_estimated_delivery_date else None,
            "delivery_days": float(r.delivery_days) if r.delivery_days is not None else None,
            "is_late": r.is_late,
            "customer_unique_id": r.customer_unique_id.strip(),
            "city": r.city,
            "state": r.state,
            "item_count": r.item_count,
            "items_price": float(r.items_price),
            "freight_total": float(r.freight_total),
            "payment_total": float(r.payment_total),
            "payment_types": r.payment_types,
        }
        for r in rows
    ]

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "items": items,
    }


def get_order_detail(db: Session, order_id: str) -> dict | None:
    oid = order_id.strip()
    header = db.execute(
        text("""
            SELECT o.order_id,
                   o.order_status,
                   o.order_purchase_timestamp,
                   o.order_approved_at,
                   o.order_delivered_carrier_date,
                   o.order_delivered_customer_date,
                   o.order_estimated_delivery_date,
                   o.delivery_days,
                   o.delivery_delay_days,
                   o.is_late,
                   c.customer_id,
                   c.customer_unique_id,
                   c.zip_code_prefix,
                   INITCAP(TRIM(c.city)) AS city,
                   TRIM(c.state) AS state
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE o.order_id = :order_id
        """),
        {"order_id": oid},
    ).first()

    if not header:
        return None

    item_rows = db.execute(
        text("""
            SELECT oi.order_item_id,
                   oi.product_id,
                   COALESCE(p.product_category_name_english, p.product_category_name, 'unknown') AS category,
                   oi.seller_id,
                   INITCAP(TRIM(s.city)) AS seller_city,
                   TRIM(s.state) AS seller_state,
                   oi.price,
                   oi.freight_value
            FROM order_items oi
            LEFT JOIN products p ON p.product_id = oi.product_id
            LEFT JOIN sellers s ON s.seller_id = oi.seller_id
            WHERE oi.order_id = :order_id
            ORDER BY oi.order_item_id
        """),
        {"order_id": oid},
    ).all()

    pay_rows = db.execute(
        text("""
            SELECT payment_sequential,
                   payment_type,
                   payment_installments,
                   payment_value
            FROM order_payments
            WHERE order_id = :order_id
            ORDER BY payment_sequential
        """),
        {"order_id": oid},
    ).all()

    review_row = db.execute(
        text("""
            SELECT review_score,
                   review_comment_title,
                   review_comment_message,
                   review_creation_date,
                   review_answer_timestamp
            FROM order_reviews
            WHERE order_id = :order_id
            ORDER BY review_answer_timestamp DESC NULLS LAST, review_id
            LIMIT 1
        """),
        {"order_id": oid},
    ).first()

    return {
        "order_id": header.order_id.strip(),
        "order_status": header.order_status,
        "purchase_timestamp": header.order_purchase_timestamp.isoformat() if header.order_purchase_timestamp else None,
        "approved_at": header.order_approved_at.isoformat() if header.order_approved_at else None,
        "delivered_carrier_date": header.order_delivered_carrier_date.isoformat() if header.order_delivered_carrier_date else None,
        "delivered_customer_date": header.order_delivered_customer_date.isoformat() if header.order_delivered_customer_date else None,
        "estimated_delivery_date": header.order_estimated_delivery_date.isoformat() if header.order_estimated_delivery_date else None,
        "delivery_days": float(header.delivery_days) if header.delivery_days is not None else None,
        "delivery_delay_days": float(header.delivery_delay_days) if header.delivery_delay_days is not None else None,
        "is_late": header.is_late,
        "customer": {
            "customer_id": header.customer_id.strip(),
            "customer_unique_id": header.customer_unique_id.strip(),
            "zip_code_prefix": header.zip_code_prefix,
            "city": header.city,
            "state": header.state,
        },
        "items": [
            {
                "order_item_id": r.order_item_id,
                "product_id": r.product_id.strip(),
                "category": r.category,
                "seller_id": r.seller_id.strip(),
                "seller_city": r.seller_city,
                "seller_state": r.seller_state,
                "price": float(r.price),
                "freight_value": float(r.freight_value),
            }
            for r in item_rows
        ],
        "payments": [
            {
                "payment_sequential": r.payment_sequential,
                "payment_type": r.payment_type,
                "payment_installments": r.payment_installments,
                "payment_value": float(r.payment_value),
            }
            for r in pay_rows
        ],
        "review": {
            "review_score": review_row.review_score,
            "comment_title": review_row.review_comment_title,
            "comment_message": review_row.review_comment_message,
            "creation_date": review_row.review_creation_date.isoformat() if review_row.review_creation_date else None,
            "answer_timestamp": review_row.review_answer_timestamp.isoformat() if review_row.review_answer_timestamp else None,
        }
        if review_row
        else None,
    }