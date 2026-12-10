"""Sales analytics endpoints (login required)."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routes.auth import get_current_user
from app.services import sales as svc

router = APIRouter(prefix="/sales", tags=["Sales"], dependencies=[Depends(get_current_user)])

DEFAULT_START = date(2017, 1, 1)   # first full month in the dataset
DEFAULT_END = date(2018, 8, 31)    # last full month


def date_range(
    start: date = Query(DEFAULT_START),
    end: date = Query(DEFAULT_END),
) -> tuple[date, date]:
    if start > end:
        raise HTTPException(400, "start date must not be after end date")
    return start, end


@router.get("/summary")
def summary(rng=Depends(date_range), db: Session = Depends(get_db)):
    return svc.get_summary(db, *rng)


@router.get("/trend")
def trend(
    granularity: Literal["day", "week", "month"] = "month",
    rng=Depends(date_range),
    db: Session = Depends(get_db),
):
    return svc.get_trend(db, *rng, granularity)


@router.get("/payment-methods")
def payment_methods(rng=Depends(date_range), db: Session = Depends(get_db)):
    return svc.get_payment_methods(db, *rng)


@router.get("/categories")
def categories(limit: int = Query(10, ge=1, le=50), rng=Depends(date_range),
               db: Session = Depends(get_db)):
    return svc.get_category_sales(db, *rng, limit)