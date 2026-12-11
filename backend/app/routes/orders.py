"""Orders management endpoints (login required)."""
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routes.auth import get_current_user
from app.services import orders as svc

router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
    dependencies=[Depends(get_current_user)],
)


@router.get("")
def list_orders(
    q: str | None = Query(default=None, max_length=64),
    status: str | None = Query(default=None, max_length=20),
    state: str | None = Query(default=None, min_length=2, max_length=2),
    payment_type: str | None = Query(default=None, max_length=20),
    late_only: bool = Query(default=False),
    start: date | None = Query(default=None),
    end: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    db: Session = Depends(get_db),
):
    return svc.list_orders(
        db=db,
        q=q,
        status=status,
        state=state,
        payment_type=payment_type,
        late_only=late_only,
        start=start,
        end=end,
        page=page,
        page_size=page_size,
    )


@router.get("/{order_id}")
def order_detail(order_id: str, db: Session = Depends(get_db)):
    detail = svc.get_order_detail(db, order_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Order not found")
    return detail