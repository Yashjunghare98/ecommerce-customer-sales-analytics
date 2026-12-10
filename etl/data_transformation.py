"""ETL stage 2 (Transform) for ShopInsight.

Adds calculated columns, applies manual English names for the two
untranslated categories, and validates relationships between tables.
Orphan rows (broken foreign keys) are removed and counted, never hidden.
"""
import pandas as pd

from data_cleaning import clean_all, log, CLEANING_LOG

# Verified from the log: these two categories have no English name in the
# source translation file. Names below are our own translations.
MANUAL_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_and_food_preparers",
}


def apply_manual_translations(products: pd.DataFrame) -> pd.DataFrame:
    mask = products["product_category_name"].isin(MANUAL_TRANSLATIONS)
    products.loc[mask, "product_category_name_english"] = (
        products.loc[mask, "product_category_name"].map(MANUAL_TRANSLATIONS)
    )
    log("products", "manual English category names applied", mask.sum())
    return products


def add_order_columns(orders: pd.DataFrame) -> pd.DataFrame:
    """Derived delivery metrics. Undelivered orders keep NULL values."""
    orders = orders.copy()
    delivered = orders["order_delivered_customer_date"]
    orders["delivery_days"] = (
        (delivered - orders["order_purchase_timestamp"]).dt.total_seconds() / 86400
    ).round(2)
    orders["delivery_delay_days"] = (
        (delivered - orders["order_estimated_delivery_date"]).dt.total_seconds() / 86400
    ).round(2)
    orders["is_late"] = (
        delivered > orders["order_estimated_delivery_date"]
    ).where(delivered.notna())
    orders["purchase_month"] = (
        orders["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    )
    return orders


def add_item_columns(items: pd.DataFrame) -> pd.DataFrame:
    items = items.copy()
    items["item_total"] = (items["price"] + items["freight_value"]).round(2)
    return items


def drop_orphans(child: pd.DataFrame, child_name: str, key: str,
                 parent: pd.DataFrame, parent_key: str) -> pd.DataFrame:
    """Keep only child rows whose key exists in the parent table."""
    valid = child[key].isin(parent[parent_key])
    removed = int((~valid).sum())
    log(child_name, f"orphan rows removed (no matching {parent_key})", removed)
    return child[valid]


def transform_all() -> dict[str, pd.DataFrame]:
    t = clean_all()

    t["products"] = apply_manual_translations(t["products"])
    t["orders"] = add_order_columns(t["orders"])
    t["order_items"] = add_item_columns(t["order_items"])

    # Relationship validation, parents first
    t["orders"] = drop_orphans(t["orders"], "orders", "customer_id",
                               t["customers"], "customer_id")
    t["order_items"] = drop_orphans(t["order_items"], "order_items", "order_id",
                                    t["orders"], "order_id")
    t["order_items"] = drop_orphans(t["order_items"], "order_items", "product_id",
                                    t["products"], "product_id")
    t["order_items"] = drop_orphans(t["order_items"], "order_items", "seller_id",
                                    t["sellers"], "seller_id")
    t["order_payments"] = drop_orphans(t["order_payments"], "order_payments", "order_id",
                                       t["orders"], "order_id")
    t["order_reviews"] = drop_orphans(t["order_reviews"], "order_reviews", "order_id",
                                      t["orders"], "order_id")
    return t


if __name__ == "__main__":
    tables = transform_all()
    print("Transformed tables:")
    for name, df in tables.items():
        print(f"  {name:<30} {len(df):>9,} rows | {df.shape[1]} columns")

    o = tables["orders"]
    print("\nDelivery metrics (real values from the data):")
    print(f"  Orders with delivery_days: {o['delivery_days'].notna().sum():,}")
    print(f"  Average delivery_days:     {o['delivery_days'].mean():.2f}")
    print(f"  Late orders:               {int(o['is_late'].sum()):,}")

    print("\nTransformation log:")
    for e in CLEANING_LOG:
        print(f"  [{e['table']}] {e['action']}: {e['rows_affected']:,}")