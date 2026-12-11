"""Report preview and CSV / Excel (.xlsx) download endpoints (login required)."""
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routes.auth import get_current_user
from app.services import reports as svc

router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
    dependencies=[Depends(get_current_user)],
)

ReportType = Literal["sales", "customers", "products", "regions"]


@router.get("/preview")
def preview_report(
    report_type: ReportType = Query(default="sales"),
    start: date = Query(default=date(2017, 1, 1)),
    end: date = Query(default=date(2018, 8, 31)),
    db: Session = Depends(get_db),
):
    if start > end:
        raise HTTPException(status_code=400, detail="Start date must not be after end date.")
    return svc.get_report_data(db, report_type=report_type, start=start, end=end)


@router.get("/export")
def export_report(
    report_type: ReportType = Query(default="sales"),
    fmt: Literal["csv", "xlsx"] = Query(default="xlsx"),
    start: date = Query(default=date(2017, 1, 1)),
    end: date = Query(default=date(2018, 8, 31)),
    db: Session = Depends(get_db),
):
    if start > end:
        raise HTTPException(status_code=400, detail="Start date must not be after end date.")
    report = svc.get_report_data(db, report_type=report_type, start=start, end=end)
    filename = f"shopinsight_{report_type}_report.{fmt}"

    if fmt == "csv":
        content = svc.render_csv(report)
        media_type = "text/csv; charset=utf-8"
    else:
        content = svc.render_xlsx(report)
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )