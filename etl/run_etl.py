"""Runs the full ShopInsight ETL and writes a data quality report.

Usage:  python etl\\run_etl.py
Every number in the report is measured from the database after loading.
"""
import json
from datetime import datetime

from sqlalchemy import text

from db import PROJECT_ROOT, get_engine
from data_cleaning import CLEANING_LOG
from data_loading import load_all, LOAD_ORDER

REPORT_JSON = PROJECT_ROOT / "docs" / "data_quality_report.json"
REPORT_TXT = PROJECT_ROOT / "docs" / "data_quality_report.txt"

# (check name, SQL returning a single number of "bad" rows; 0 = pass)
QUALITY_CHECKS = [
    ("Orders without items",
     "SELECT COUNT(*) FROM orders o LEFT JOIN order_items i ON i.order_id = o.order_id "
     "WHERE i.order_id IS NULL"),
    ("Orders without payments",
     "SELECT COUNT(*) FROM orders o LEFT JOIN order_payments p ON p.order_id = o.order_id "
     "WHERE p.order_id IS NULL"),
    ("Delivered orders missing delivery date",
     "SELECT COUNT(*) FROM orders WHERE order_status = 'delivered' "
     "AND order_delivered_customer_date IS NULL"),
    ("Delivery date earlier than purchase date",
     "SELECT COUNT(*) FROM orders WHERE order_delivered_customer_date < order_purchase_timestamp"),
    ("Negative or zero item prices",
     "SELECT COUNT(*) FROM order_items WHERE price <= 0"),
    ("Negative payment values",
     "SELECT COUNT(*) FROM order_payments WHERE payment_value < 0"),
    ("Customers with zip code missing in geolocation",
     "SELECT COUNT(*) FROM customers c LEFT JOIN geolocation g "
     "ON g.zip_code_prefix = c.zip_code_prefix WHERE g.zip_code_prefix IS NULL"),
    ("Sellers with zip code missing in geolocation",
     "SELECT COUNT(*) FROM sellers s LEFT JOIN geolocation g "
     "ON g.zip_code_prefix = s.zip_code_prefix WHERE g.zip_code_prefix IS NULL"),
]


def run() -> None:
    started = datetime.now()
    load_all()

    engine = get_engine()
    report = {
        "run_started": started.isoformat(timespec="seconds"),
        "run_finished": None,
        "row_counts": {},
        "cleaning_log": CLEANING_LOG,
        "quality_checks": [],
    }

    with engine.connect() as conn:
        for t in LOAD_ORDER:
            report["row_counts"][t] = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
        for name, sql in QUALITY_CHECKS:
            bad = conn.execute(text(sql)).scalar()
            report["quality_checks"].append(
                {"check": name, "bad_rows": int(bad), "status": "PASS" if bad == 0 else "REVIEW"}
            )

    report["run_finished"] = datetime.now().isoformat(timespec="seconds")
    REPORT_JSON.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    lines = [f"ShopInsight data quality report ({report['run_finished']})", "", "Row counts:"]
    lines += [f"  {t:<30} {n:>9,}" for t, n in report["row_counts"].items()]
    lines += ["", "Cleaning log:"]
    lines += [f"  [{e['table']}] {e['action']}: {e['rows_affected']:,}" for e in CLEANING_LOG]
    lines += ["", "Quality checks:"]
    lines += [f"  [{c['status']}] {c['check']}: {c['bad_rows']:,}" for c in report["quality_checks"]]
    REPORT_TXT.write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    print(f"\nReports saved to {REPORT_TXT} and {REPORT_JSON}")


if __name__ == "__main__":
    run()