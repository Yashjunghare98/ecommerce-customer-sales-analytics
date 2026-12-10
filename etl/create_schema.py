"""Creates all ShopInsight tables by running sql/schema.sql."""
from sqlalchemy import inspect

from db import PROJECT_ROOT, get_engine

SCHEMA_FILE = PROJECT_ROOT / "sql" / "schema.sql"


def create_schema() -> None:
    sql = SCHEMA_FILE.read_text(encoding="utf-8")
    engine = get_engine()
    with engine.begin() as conn:  # one transaction: all or nothing
        conn.exec_driver_sql(sql)

    tables = sorted(inspect(engine).get_table_names())
    print(f"Schema created. {len(tables)} tables:")
    for t in tables:
        print(f"  - {t}")


if __name__ == "__main__":
    create_schema()