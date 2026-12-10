"""ETL stage 3 (Load) for ShopInsight.

Loads the transformed tables into PostgreSQL in dependency order.
Tables are emptied first, so the load can be re-run safely.
"""
import pandas as pd
from sqlalchemy import text

from db import get_engine
from data_transformation import transform_all, CLEANING_LOG

# Parents first, children last
LOAD_ORDER = [
    "product_category_translation",
    "geolocation",
    "customers",
    "sellers",
    "products",
    "orders",
    "order_items",
    "order_payments",
    "order_reviews",
]

# Tables whose DataFrame columns must match the database column order/names
COLUMNS = {
    "product_category_translation": ["product_category_name", "product_category_name_english"],
    "geolocation": ["zip_code_prefix", "lat", "lng", "city", "state"],
    "customers": ["customer_id", "customer_unique_id", "zip_code_prefix", "city", "state"],
    "sellers": ["seller_id", "zip_code_prefix", "city", "state"],
    "products": [
        "product_id", "product_category_name", "product_category_name_english",
        "product_name_length", "product_description_length", "product_photos_qty",
        "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm",
    ],
    "orders": [
        "order_id", "customer_id", "order_status", "order_purchase_timestamp",
        "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
        "delivery_days", "delivery_delay_days", "is_late", "purchase_month",
    ],
    "order_items": [
        "order_id", "order_item_id", "product_id", "seller_id",
        "shipping_limit_date", "price", "freight_value", "item_total",
    ],
    "order_payments": [
        "order_id", "payment_sequential", "payment_type",
        "payment_installments", "payment_value",
    ],
    "order_reviews": [
        "review_id", "order_id", "review_score", "review_comment_title",
        "review_comment_message", "review_creation_date", "review_answer_timestamp",
    ],
}


def load_all() -> None:
    tables = transform_all()
    engine = get_engine()

    with engine.begin() as conn:  # one transaction: all tables or nothing
        # Empty children first so foreign keys never block the delete
        for name in reversed(LOAD_ORDER):
            conn.execute(text(f"DELETE FROM {name}"))

        for name in LOAD_ORDER:
            df = tables[name][COLUMNS[name]].copy()
            # Convert pandas NA/NaT to None so PostgreSQL stores NULL
            df = df.astype(object).where(df.notna(), None)
            df.to_sql(name, conn, if_exists="append", index=False,
                      method="multi", chunksize=5000)
            print(f"  loaded {name:<30} {len(df):>9,} rows")

    # Verify against the database itself
    print("\nVerification (row counts read back from PostgreSQL):")
    with engine.connect() as conn:
        for name in LOAD_ORDER:
            n = conn.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            print(f"  {name:<30} {n:>9,}")


if __name__ == "__main__":
    print("Loading into PostgreSQL...")
    load_all()