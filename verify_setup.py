import sys

def check(name, import_name=None):
    try:
        module = __import__(import_name or name)
        print(f"[OK]   {name}: {getattr(module, '__version__', 'installed')}")
    except ImportError:
        print(f"[FAIL] {name} is NOT installed")

print(f"Python: {sys.version}")
print("-" * 40)
check("pandas")
check("numpy")
check("sqlalchemy")
check("psycopg2")
check("dotenv")