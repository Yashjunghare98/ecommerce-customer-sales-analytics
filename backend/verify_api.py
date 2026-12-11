"""Automated API verification, metric reconciliation, and SQL EXPLAIN ANALYZE benchmark."""
import time
import httpx
from sqlalchemy import text
from app.core.security import create_access_token
from app.database.session import SessionLocal

BASE_URL = "http://127.0.0.1:8000"


def get_token() -> str:
    db = SessionLocal()
    try:
        row = db.execute(
            text("SELECT email, role FROM users WHERE role = 'admin' AND is_active = TRUE ORDER BY id LIMIT 1")
        ).first()
        if not row:
            raise RuntimeError("No active admin user found in the users table.")
        return create_access_token(row.email, row.role)
    finally:
        db.close()


def benchmark_endpoints(client: httpx.Client, headers: dict):
    endpoints = [
        ("GET", "/dashboard/kpis", None),
        ("GET", "/dashboard/monthly-revenue", None),
        ("GET", "/dashboard/category-revenue", None),
        ("GET", "/dashboard/order-status", None),
        ("GET", "/dashboard/recent-orders", None),
        ("GET", "/sales/summary", {"start": "2017-01-01", "end": "2018-08-31"}),
        ("GET", "/sales/trend", {"start": "2017-01-01", "end": "2018-08-31", "granularity": "month"}),
        ("GET", "/sales/payment-methods", {"start": "2017-01-01", "end": "2018-08-31"}),
        ("GET", "/sales/categories", {"start": "2017-01-01", "end": "2018-08-31", "limit": 10}),
        ("GET", "/customers/summary", None),
        ("GET", "/customers/repeat-distribution", None),
        ("GET", "/customers/segments", None),
        ("GET", "/customers/cohorts", None),
        ("GET", "/products/top", {"limit": 10}),
        ("GET", "/products/categories", None),
        ("GET", "/products/reviews", None),
        ("GET", "/products/low-performers", {"limit": 10, "min_orders": 20}),
        ("GET", "/regions/states", None),
        ("GET", "/regions/cities", {"limit": 15}),
        ("GET", "/regions/geo-coverage", None),
        ("GET", "/orders", {"page": 1, "page_size": 20}),
        ("GET", "/reports/preview", {"report_type": "sales"}),
        ("GET", "/reports/export", {"report_type": "customers", "fmt": "xlsx"}),
        ("GET", "/admin/overview", None),
        ("GET", "/admin/data-quality", None),
        ("GET", "/admin/users", None),
        ("GET", "/admin/settings", None),
    ]

    print("\n=== 1. ENDPOINT STATUS & LATENCY AUDIT ===")
    payloads = {}
    slow = []
    for method, path, params in endpoints:
        t0 = time.perf_counter()
        res = client.request(method, f"{BASE_URL}{path}", params=params, headers=headers)
        ms = round((time.perf_counter() - t0) * 1000, 1)
        status = "OK" if res.status_code == 200 else f"FAIL ({res.status_code})"
        flag = "  <-- SLOW (>500ms)" if ms > 500 else ""
        print(f"  {path:<34} {status:<10} {ms:>6} ms{flag}")
        if res.status_code != 200:
            raise RuntimeError(f"Endpoint failed: {path} -> {res.status_code}: {res.text}")
        if ms > 500:
            slow.append((path, ms))
        if "export" not in path:
            payloads[path] = res.json()

    return payloads, slow


def verify_metrics(payloads: dict):
    print("\n=== 2. VERIFIED METRIC RECONCILIATION ===")
    kpis = payloads["/dashboard/kpis"]
    assert kpis["total_orders"] == 98199, f"Expected 98199 orders, got {kpis['total_orders']}"
    assert kpis["total_revenue"] == 13494400.74, f"Expected 13494400.74, got {kpis['total_revenue']}"
    assert kpis["returning_customer_rate"] == 3.04, f"Expected 3.04%, got {kpis['returning_customer_rate']}"
    print("  [PASS] Executive KPIs: 98,199 valid orders | R$ 13,494,400.74 | 3.04% returning rate")

    top_cat = payloads["/dashboard/category-revenue"][0]
    assert top_cat["category"] == "health_beauty" and top_cat["revenue"] == 1255695.13
    print("  [PASS] Top Category: health_beauty (R$ 1,255,695.13)")

    top_state = payloads["/regions/states"][0]
    assert top_state["state"] == "SP" and top_state["revenue"] == 5163867.22
    print("  [PASS] Top State: SP (R$ 5,163,867.22 / 38.27%)")

    geo = payloads["/regions/geo-coverage"]
    assert geo["missing_geo_records"] == 278
    print("  [PASS] Geolocation Coverage: 278 missing zip records documented")

    orders = payloads["/orders"]
    assert orders["total"] == 99441
    print("  [PASS] Total Orders in DB: 99,441")


def run_explain_analyze():
    print("\n=== 3. SQL EXPLAIN ANALYZE (HEAVIEST QUERIES) ===")
    db = SessionLocal()
    queries = {
        "Orders Search + Pagination": """
            EXPLAIN (ANALYZE, BUFFERS)
            SELECT o.order_id, o.order_status, o.order_purchase_timestamp, c.city, c.state
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE o.order_status = 'delivered' AND TRIM(c.state) = 'SP'
            ORDER BY o.order_purchase_timestamp DESC
            LIMIT 20 OFFSET 0
        """,
        "Customer RFM Segmentation": """
            EXPLAIN (ANALYZE, BUFFERS)
            SELECT c.customer_unique_id, COUNT(DISTINCT o.order_id) AS orders, SUM(i.price) AS spend
            FROM orders o
            JOIN order_items i ON i.order_id = o.order_id
            JOIN customers c ON c.customer_id = o.customer_id
            WHERE o.order_status NOT IN ('canceled', 'unavailable')
            GROUP BY c.customer_unique_id
        """,
    }
    try:
        for name, sql in queries.items():
            lines = [r[0] for r in db.execute(text(sql)).all()]
            exec_line = next((l for l in lines if "Execution Time" in l), lines[-1])
            print(f"  {name}: {exec_line.strip()}")
    finally:
        db.close()


if __name__ == "__main__":
    with httpx.Client(timeout=15.0) as client:
        token = get_token()
        headers = {"Authorization": f"Bearer {token}"}
        payloads, slow = benchmark_endpoints(client, headers)
        verify_metrics(payloads)
        run_explain_analyze()
        if slow:
            print(f"\n[WARN] {len(slow)} slow endpoint(s) > 500ms: {slow}")
        else:
            print("\n[ALL CHECKS PASSED] Every endpoint returned 200 OK in < 500ms with verified numbers.")