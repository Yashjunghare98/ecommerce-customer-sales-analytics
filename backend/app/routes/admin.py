"""Admin panel endpoints (administrator role required)."""
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.routes.auth import require_admin
from app.schemas.auth import UserOut
from app.services import admin as svc

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)


class UserUpdateRequest(BaseModel):
    role: Literal["admin", "user"] | None = None
    is_active: bool | None = None


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    return svc.get_overview(db)


@router.get("/data-quality")
def data_quality():
    return svc.get_data_quality_report()


@router.get("/users")
def users(db: Session = Depends(get_db)):
    return svc.list_users(db)


@router.patch("/users/{user_id}")
def patch_user(
    user_id: int,
    body: UserUpdateRequest,
    current_admin: UserOut = Depends(require_admin),
    db: Session = Depends(get_db),
):
    result = svc.update_user(
        db=db,
        target_user_id=user_id,
        actor_user_id=current_admin.id,
        role=body.role,
        is_active=body.is_active,
    )
    if result == "not_found":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    if result == "cannot_change_own_role":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot change your own admin role")
    if result == "cannot_deactivate_self":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot deactivate your own account")
    return result


@router.get("/settings")
def settings():
    return svc.get_settings_summary()