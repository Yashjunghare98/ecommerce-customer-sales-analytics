"""Phase 2: Explore the raw Olist dataset.

Prints shape, columns, data types, missing values and duplicates
for every CSV file. Only real values from the files are reported.
"""
from pathlib import Path
import pandas as pd

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

FILES = [
    "olist_orders_dataset.csv",
    "olist_customers_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_products_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_sellers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "product_category_name_translation.csv",
]

def explore(filename: str) -> None:
    path = RAW_DIR / filename
    print("=" * 70)
    print(f"FILE: {filename}")
    print("=" * 70)

    if not path.exists():
        print("[MISSING] File not found in data/raw\n")
        return

    df = pd.read_csv(path)
    print(f"Rows: {len(df):,} | Columns: {df.shape[1]}")
    print(f"Duplicate rows: {df.duplicated().sum():,}\n")

    summary = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "missing": df.isna().sum(),
        "missing_%": (df.isna().mean() * 100).round(2),
        "unique": df.nunique(),
    })
    print(summary.to_string())
    print("\nFirst 3 rows:")
    print(df.head(3).to_string())
    print()

if __name__ == "__main__":
    for f in FILES:
        explore(f)