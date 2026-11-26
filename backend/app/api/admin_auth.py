from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_csrf
from app.core.config import get_settings
from app.core.db import get_db
from app.core.ratelimit import enforce_limit
from app.core.security import (
    COOKIE_MAX_AGE,
    COOKIE_NAME,
    create_access_token,
    hash_password,
    verify_password,
)
from app.models import AdminUser
from app.schemas.common import LoginIn, LoginOut, PasswordChangeIn

router = APIRouter(prefix="/api/admin")


@router.post("/login", response_model=LoginOut)
def login(payload: LoginIn, request: Request, response: Response, session: Session = Depends(get_db)) -> LoginOut:
    enforce_limit(request, key="login", limit=5, window=timedelta(minutes=15))
    user = session.scalar(select(AdminUser).where(AdminUser.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    response.set_cookie(COOKIE_NAME, create_access_token(user.id), max_age=COOKIE_MAX_AGE, httponly=True,
                        secure=get_settings().cookie_secure, samesite="lax", path="/")
    return LoginOut(username=user.username)


@router.post("/logout", dependencies=[Depends(require_csrf)])
def logout(response: Response) -> dict[str, str]:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=get_settings().cookie_secure, samesite="lax")
    return {"detail": "Logged out"}


@router.get("/me", response_model=LoginOut)
def me(user_id: int = Depends(require_admin), session: Session = Depends(get_db)) -> LoginOut:
    user = session.get(AdminUser, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return LoginOut(username=user.username)


@router.put("/password", dependencies=[Depends(require_csrf)])
def change_password(payload: PasswordChangeIn, user_id: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, str]:
    user = session.get(AdminUser, user_id)
    if user is None or not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    session.commit()
    return {"detail": "Password updated"}
