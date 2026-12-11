"""ShopInsight API entry point."""
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.routes import auth, dashboard, sales, customers, products, regions, orders, reports, admin
from app.core.config import settings
from app.database.session import get_db


app = FastAPI(
    title="ShopInsight API",
    description="E-commerce sales, customer and business intelligence API (Olist dataset).",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
    allow_origin_regex=r"https://ecommerce-customer-sales-analytics.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(sales.router)
app.include_router(customers.router)
app.include_router(products.router)
app.include_router(regions.router)
app.include_router(orders.router)
app.include_router(reports.router)
app.include_router(admin.router)

@app.get("/health", tags=["System"])
def health(db: Session = Depends(get_db)):
    """Confirms the API is up and the database answers."""
    orders = db.execute(text("SELECT COUNT(*) FROM orders")).scalar()
    return {"status": "ok", "database": "connected", "orders_in_db": orders}