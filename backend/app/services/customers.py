"""Customer analytics. Customers = customer_unique_id (real people)."""
from app.core.cache import ttl_cache
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.dashboard import VALID

# One row per person: first/last purchase, number of orders, spend
PERSON_CTE = f"""
WITH person AS (
    SELECT c.customer_unique_id,
           MIN(o.order_purchase_timestamp) AS first_purchase,
           MAX(o.order_purchase_timestamp) AS last_purchase,
           COUNT(DISTINCT o.order_id)      AS orders,
           SUM(i.price)                    AS spend
    FROM orders o
    JOIN order_items i ON i.order_id = o.order_id
    JOIN customers c   ON c.customer_id = o.customer_id
    WHERE {VALID}
    GROUP BY c.customer_unique_id
)
"""

@ttl_cache()
def get_summary(db: Session) -> dict:
    r = db.execute(text(PERSON_CTE + """
        SELECT COUNT(*)                          AS customers,
               COUNT(*) FILTER (WHERE orders>1)  AS returning,
               ROUND(AVG(spend), 2)              AS avg_spend,
               ROUND(SUM(spend) / COUNT(*), 2)   AS clv_observed
        FROM person
    """)).one()
    return {
        "total_customers": r.customers,
        "returning_customers": r.returning,
        "new_customers": r.customers - r.returning,
        "returning_rate": round(100.0 * r.returning / r.customers, 2),
        "avg_spend_per_customer": float(r.avg_spend),
        "observed_clv": float(r.clv_observed),
        "clv_note": "Observed value over the dataset period (about 2 years), not a forecast.",
    }

@ttl_cache()
def get_repeat_distribution(db: Session) -> list[dict]:
    rows = db.execute(text(PERSON_CTE + """
        SELECT CASE WHEN orders = 1 THEN '1 order'
                    WHEN orders = 2 THEN '2 orders'
                    ELSE '3+ orders' END AS segment,
               COUNT(*) AS customers,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
        FROM person GROUP BY 1 ORDER BY 1
    """)).all()
    return [{"segment": r.segment, "customers": r.customers, "pct": float(r.pct)} for r in rows]

@ttl_cache()
def get_segments(db: Session) -> list[dict]:
    """Rule-based RFM segments (97% bought once, so quintiles are meaningless)."""
    rows = db.execute(text(PERSON_CTE + """
        , ref AS (SELECT MAX(order_purchase_timestamp)::date AS d FROM orders),
        scored AS (
            SELECT p.*, (ref.d - p.last_purchase::date) AS recency_days
            FROM person p CROSS JOIN ref
        )
        SELECT CASE
                 WHEN orders >= 3                          THEN 'Loyal (3+ orders)'
                 WHEN orders = 2 AND recency_days <= 180   THEN 'Active repeat'
                 WHEN orders = 2                           THEN 'Lapsed repeat'
                 WHEN spend >= 300 AND recency_days <= 180 THEN 'High-value new'
                 WHEN spend >= 300                         THEN 'High-value at risk'
                 WHEN recency_days <= 180                  THEN 'Recent one-time'
                 ELSE 'Inactive one-time'
               END AS segment,
               COUNT(*)                    AS customers,
               ROUND(SUM(spend), 2)        AS revenue,
               ROUND(AVG(spend), 2)        AS avg_spend,
               ROUND(AVG(recency_days), 0) AS avg_recency_days
        FROM scored GROUP BY 1 ORDER BY revenue DESC
    """)).all()
    return [{"segment": r.segment, "customers": r.customers, "revenue": float(r.revenue),
             "avg_spend": float(r.avg_spend), "avg_recency_days": int(r.avg_recency_days)} for r in rows]

@ttl_cache()
def get_cohorts(db: Session) -> dict:
    """Cohort = month of first purchase; retention = share ordering again in month N."""
    rows = db.execute(text(f"""
        WITH first AS (
            SELECT c.customer_unique_id, MIN(o.order_purchase_timestamp) AS first_ts
            FROM orders o JOIN order_items i ON i.order_id=o.order_id
            JOIN customers c ON c.customer_id=o.customer_id
            WHERE {VALID} GROUP BY 1
        ),
        activity AS (
            SELECT DISTINCT c.customer_unique_id,
                   date_trunc('month', o.order_purchase_timestamp)::date AS act_month
            FROM orders o JOIN order_items i ON i.order_id=o.order_id
            JOIN customers c ON c.customer_id=o.customer_id
            WHERE {VALID}
        )
        SELECT date_trunc('month', f.first_ts)::date AS cohort,
               (EXTRACT(YEAR FROM age(a.act_month, date_trunc('month', f.first_ts))) * 12
                + EXTRACT(MONTH FROM age(a.act_month, date_trunc('month', f.first_ts))))::int AS month_n,
               COUNT(DISTINCT a.customer_unique_id) AS customers
        FROM first f JOIN activity a USING (customer_unique_id)
        WHERE f.first_ts >= '2017-01-01' AND f.first_ts < '2018-07-01'
        GROUP BY 1, 2 ORDER BY 1, 2
    """)).all()
    size = {r.cohort: r.customers for r in rows if r.month_n == 0}
    out = [{"cohort": r.cohort.isoformat(), "month": r.month_n, "customers": r.customers,
            "retention_pct": round(100.0 * r.customers / size[r.cohort], 2)}
           for r in rows if r.month_n <= 6 and r.cohort in size]
    return {"note": "Cohorts Jan 2017 to Jun 2018, first 6 months. Later cohorts lack follow-up time.",
            "cells": out}