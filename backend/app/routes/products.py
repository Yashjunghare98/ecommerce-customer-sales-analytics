"""Product analytics endpoints (login required)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routes.auth import get_current_user
from app.services import products as svc

router = APIRouter(
    prefix="/products",
    tags=["Products"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/top")
def top_products(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    return svc.get_top_products(db, limit)


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    return svc.get_category_performance(db)


@router.get("/reviews")
def reviews(db: Session = Depends(get_db)):
    return svc.get_review_distribution(db)


@router.get("/low-performers")
def low_performers(
    limit: int = Query(10, ge=1, le=50),
    min_orders: int = Query(20, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return svc.get_low_performers(db, limit, min_orders)