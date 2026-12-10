"""ETL stage 1 (Extract + Clean) for ShopInsight.

Loads the 9 raw Olist CSVs, validates them, fixes types, removes
duplicates where appropriate and returns clean DataFrames.
Every cleaning action is recorded in a log so the data quality
report only contains real counts.
"""
from pathlib import Path

import pandas as pd

from db import PROJECT_ROOT

RAW_DIR = PROJECT_ROOT / "data" / "raw"

# Expected columns per file (used for validation)
EXPECTED_COLUMNS = {
    "olist_orders_dataset.csv": [
        "order_id", "customer_id", "order_status", "order_purchase_timestamp",
        "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
    ],
    "olist_customers_dataset.csv": [
        "customer_id", "customer_unique_id", "customer_zip_code_prefix",
        "customer_city", "customer_state",
    ],
    "olist_order_items_dataset.csv": [
        "order_id", "order_item_id", "product_id", "seller_id",
        "shipping_limit_date", "price", "freight_value",
    ],
    "olist_order_payments_dataset.csv": [
        "order_id", "payment_sequential", "payment_type",
        "payment_installments", "payment_value",
    ],
    "olist_products_dataset.csv": [
        "product_id", "product_category_name", "product_name_lenght",
        "product_description_lenght", "product_photos_qty", "product_weight_g",
        "product_length_cm", "product_height_cm", "product_width_cm",
    ],
    "olist_order_reviews_dataset.csv": [
        "review_id", "order_id", "review_score", "review_comment_title",
        "review_comment_message", "review_creation_date",
        "review_answer_timestamp",
    ],
    "olist_sellers_dataset.csv": [
        "seller_id", "seller_zip_code_prefix", "seller_city", "seller_state",
    ],
    "olist_geolocation_dataset.csv": [
        "geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng",
        "geolocation_city", "geolocation_state",
    ],
    "product_category_name_translation.csv": [
        "product_category_name", "product_category_name_english",
    ],
}

# Collected cleaning actions, used later by the data quality report
CLEANING_LOG: list[dict] = []


def log(table: str, action: str, count: int) -> None:
    CLEANING_LOG.append({"table": table, "action": action, "rows_affected": int(count)})


def load_csv(filename: str) -> pd.DataFrame:
    """Extract: read one CSV and validate that it exists and has the expected columns."""
    path = RAW_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing input file: {path}")
    df = pd.read_csv(path)
    missing = set(EXPECTED_COLUMNS[filename]) - set(df.columns)
    if missing:
        raise ValueError(f"{filename} is missing columns: {sorted(missing)}")
    return df


def clean_orders() -> pd.DataFrame:
    df = load_csv("olist_orders_dataset.csv")
    date_cols = [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in date_cols:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    before = len(df)
    df = df.drop_duplicates(subset="order_id")
    log("orders", "duplicate order_id removed", before - len(df))
    return df


def clean_customers() -> pd.DataFrame:
    df = load_csv("olist_customers_dataset.csv")
    df = df.rename(columns={
        "customer_zip_code_prefix": "zip_code_prefix",
        "customer_city": "city",
        "customer_state": "state",
    })
    before = len(df)
    df = df.drop_duplicates(subset="customer_id")
    log("customers", "duplicate customer_id removed", before - len(df))
    df["city"] = df["city"].str.strip().str.lower()
    df["state"] = df["state"].str.strip().str.upper()
    return df


def clean_sellers() -> pd.DataFrame:
    df = load_csv("olist_sellers_dataset.csv")
    df = df.rename(columns={
        "seller_zip_code_prefix": "zip_code_prefix",
        "seller_city": "city",
        "seller_state": "state",
    })
    df = df.drop_duplicates(subset="seller_id")
    df["city"] = df["city"].str.strip().str.lower()
    df["state"] = df["state"].str.strip().str.upper()
    return df


def clean_products() -> pd.DataFrame:
    df = load_csv("olist_products_dataset.csv")
    # Fix the misspelled column names in the source file
    df = df.rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    })
    missing_cat = df["product_category_name"].isna().sum()
    df["product_category_name"] = df["product_category_name"].fillna("unknown")
    log("products", "missing category set to 'unknown'", missing_cat)

    # Integer-like columns arrive as floats because of NaN; use nullable ints
    for col in ["product_name_length", "product_description_length", "product_photos_qty"]:
        df[col] = df[col].astype("Int64")

    df = df.drop_duplicates(subset="product_id")
    return df


def clean_translation() -> pd.DataFrame:
    df = load_csv("product_category_name_translation.csv")
    return df.drop_duplicates(subset="product_category_name")


def add_english_category(products: pd.DataFrame, translation: pd.DataFrame) -> pd.DataFrame:
    """Attach English names; report categories that have no translation."""
    merged = products.merge(translation, on="product_category_name", how="left")
    no_translation = merged[
        merged["product_category_name_english"].isna()
        & (merged["product_category_name"] != "unknown")
    ]["product_category_name"].unique()
    log("products", f"categories without English name: {sorted(no_translation)}",
        merged["product_category_name_english"].isna().sum())
    merged["product_category_name_english"] = (
        merged["product_category_name_english"].fillna(merged["product_category_name"])
    )
    return merged


def clean_order_items() -> pd.DataFrame:
    df = load_csv("olist_order_items_dataset.csv")
    df["shipping_limit_date"] = pd.to_datetime(df["shipping_limit_date"], errors="coerce")
    before = len(df)
    df = df.drop_duplicates(subset=["order_id", "order_item_id"])
    log("order_items", "duplicate (order_id, order_item_id) removed", before - len(df))
    return df


def clean_order_payments() -> pd.DataFrame:
    df = load_csv("olist_order_payments_dataset.csv")
    before = len(df)
    df = df.drop_duplicates(subset=["order_id", "payment_sequential"])
    log("order_payments", "duplicate (order_id, payment_sequential) removed", before - len(df))
    return df


def clean_order_reviews() -> pd.DataFrame:
    df = load_csv("olist_order_reviews_dataset.csv")
    for col in ["review_creation_date", "review_answer_timestamp"]:
        df[col] = pd.to_datetime(df[col], errors="coerce")
    before = len(df)
    df = df.drop_duplicates(subset=["review_id", "order_id"])
    log("order_reviews", "duplicate (review_id, order_id) removed", before - len(df))
    return df


def clean_geolocation() -> pd.DataFrame:
    """One row per zip prefix: mean lat/lng and the most frequent city/state."""
    df = load_csv("olist_geolocation_dataset.csv")
    df = df.rename(columns={
        "geolocation_zip_code_prefix": "zip_code_prefix",
        "geolocation_lat": "lat",
        "geolocation_lng": "lng",
        "geolocation_city": "city",
        "geolocation_state": "state",
    })
    raw_rows = len(df)
    df["city"] = df["city"].str.strip().str.lower()
    df["state"] = df["state"].str.strip().str.upper()

    coords = df.groupby("zip_code_prefix")[["lat", "lng"]].mean()
    labels = (
        df.groupby("zip_code_prefix")[["city", "state"]]
        .agg(lambda s: s.mode().iloc[0])
    )
    out = coords.join(labels).reset_index()
    log("geolocation", "rows collapsed to one per zip prefix", raw_rows - len(out))
    return out


def clean_all() -> dict[str, pd.DataFrame]:
    """Run every cleaning step and return the clean tables."""
    CLEANING_LOG.clear()
    products = add_english_category(clean_products(), clean_translation())
    tables = {
        "geolocation": clean_geolocation(),
        "customers": clean_customers(),
        "sellers": clean_sellers(),
        "products": products,
        "orders": clean_orders(),
        "order_items": clean_order_items(),
        "order_payments": clean_order_payments(),
        "order_reviews": clean_order_reviews(),
        "product_category_translation": clean_translation(),
    }
    return tables


if __name__ == "__main__":
    result = clean_all()
    print("Cleaned tables:")
    for name, df in result.items():
        print(f"  {name:<30} {len(df):>9,} rows | {df.shape[1]} columns")
    print("\nCleaning log:")
    for entry in CLEANING_LOG:
        print(f"  [{entry['table']}] {entry['action']}: {entry['rows_affected']:,}")