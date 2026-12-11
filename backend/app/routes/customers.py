from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routes.auth import get_current_user
from app.services import customers as svc

router = APIRouter(prefix="/customers", tags=["Customers"], dependencies=[Depends(get_current_user)])


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    return svc.get_summary(db)


@router.get("/repeat-distribution")
def repeat_distribution(db: Session = Depends(get_db)):
    return svc.get_repeat_distribution(db)


@router.get("/segments")
def segments(db: Session = Depends(get_db)):
    return svc.get_segments(db)


@router.get("/cohorts")
def cohorts(db: Session = Depends(get_db)):
    return svc.get_cohorts(db)