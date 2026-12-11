"""Regional analytics endpoints (login required)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routes.auth import get_current_user
from app.services import regions as svc

router = APIRouter(
    prefix="/regions",
    tags=["Regions"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/states")
def states(db: Session = Depends(get_db)):
    return svc.get_state_performance(db)


@router.get("/cities")
def cities(
    state: str | None = Query(default=None, min_length=2, max_length=2),
    limit: int = Query(default=15, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return svc.get_top_cities(db, state=state, limit=limit)


@router.get("/geo-coverage")
def geo_coverage(db: Session = Depends(get_db)):
    return svc.get_geo_coverage(db)