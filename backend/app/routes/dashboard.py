"""Executive dashboard endpoints (login required)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routes.auth import get_current_user
from app.services import dashboard as svc

router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/kpis")
def kpis(db: Session = Depends(get_db)):
    return svc.get_kpis(db)


@router.get("/monthly-revenue")
def monthly_revenue(db: Session = Depends(get_db)):
    return svc.get_monthly_revenue(db)


@router.get("/category-revenue")
def category_revenue(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    return svc.get_category_revenue(db, limit)


@router.get("/order-status")
def order_status(db: Session = Depends(get_db)):
    return svc.get_order_status(db)


@router.get("/recent-orders")
def recent_orders(limit: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    return svc.get_recent_orders(db, limit)