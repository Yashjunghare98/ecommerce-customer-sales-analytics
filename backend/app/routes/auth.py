"""Authentication endpoints: register, login, current user."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.security import create_access_token, decode_token, hash_password, verify_password
from app.database.session import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenOut, UserOut

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer = HTTPBearer()


def _row_to_user(row) -> UserOut:
    return UserOut(id=row.id, full_name=row.full_name, email=row.email,
                   role=row.role, is_active=row.is_active)


def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
) -> UserOut:
    try:
        payload = decode_token(creds.credentials)
    except JWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")
    row = db.execute(
        text("SELECT * FROM users WHERE email = :e"), {"e": payload.get("sub")}
    ).first()
    if row is None or not row.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")
    return _row_to_user(row)


def require_admin(user: UserOut = Depends(get_current_user)) -> UserOut:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator access required")
    return user


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    exists = db.execute(text("SELECT 1 FROM users WHERE email = :e"), {"e": body.email}).first()
    if exists:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    # The first account ever created becomes the administrator
    is_first = db.execute(text("SELECT COUNT(*) FROM users")).scalar() == 0
    row = db.execute(
        text("""INSERT INTO users (full_name, email, hashed_password, role)
                VALUES (:n, :e, :p, :r) RETURNING *"""),
        {"n": body.full_name, "e": body.email,
         "p": hash_password(body.password), "r": "admin" if is_first else "user"},
    ).first()
    db.commit()
    return _row_to_user(row)


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    row = db.execute(text("SELECT * FROM users WHERE email = :e"), {"e": body.email}).first()
    if row is None or not verify_password(body.password, row.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    if not row.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is disabled")
    token = create_access_token(row.email, row.role)
    return TokenOut(access_token=token, user=_row_to_user(row))


@router.get("/me", response_model=UserOut)
def me(user: UserOut = Depends(get_current_user)):
    return user