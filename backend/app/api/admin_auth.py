from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_csrf
from app.core.db import get_db
from app.core.ratelimit import client_ip, is_limited, record
from app.core.security import clear_session_cookie, hash_password, set_session_cookie, verify_password
from app.models import AdminUser
from app.schemas.common import LoginIn, LoginOut, PasswordChangeIn

router = APIRouter(prefix="/api/admin")

# Only failed logins are counted; successful logins never use up the limit.
LOGIN_WINDOW = timedelta(minutes=15)
FAILURES_PER_IP = 5
# Caps guessing spread across many IPs. Higher than the IP limit, because reaching it also blocks the real admin.
FAILURES_PER_USERNAME = 20


def _buckets(request: Request, username: str) -> tuple[str, str]:
    return f"login-fail-ip:{client_ip(request)}", f"login-fail-user:{username.strip().lower()}"


@router.post("/login", response_model=LoginOut)
def login(payload: LoginIn, request: Request, response: Response, session: Session = Depends(get_db)) -> LoginOut:
    ip_bucket, user_bucket = _buckets(request, payload.username)
    if is_limited(ip_bucket, limit=FAILURES_PER_IP, window=LOGIN_WINDOW) or is_limited(
        user_bucket, limit=FAILURES_PER_USERNAME, window=LOGIN_WINDOW
    ):
        raise HTTPException(status_code=429, detail="Too many failed attempts. Please try again later.")
    user = session.scalar(select(AdminUser).where(AdminUser.username == payload.username))
    # verify_password(None) runs bcrypt against a dummy hash, so unknown usernames are not faster.
    if not verify_password(payload.password, user.password_hash if user else None) or user is None:
        record(ip_bucket, window=LOGIN_WINDOW)
        record(user_bucket, window=LOGIN_WINDOW)
        raise HTTPException(status_code=401, detail="Invalid username or password")
    set_session_cookie(response, user.id, user.session_version)
    return LoginOut(username=user.username)


@router.post("/logout", dependencies=[Depends(require_csrf)])
def logout(response: Response, user_id: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, str]:
    """Sign out everywhere: the token is invalidated server-side, not only removed from this browser."""
    user = session.get(AdminUser, user_id)
    if user is not None:
        user.session_version += 1
        session.commit()
    clear_session_cookie(response)
    return {"detail": "Logged out"}


@router.get("/me", response_model=LoginOut)
def me(user_id: int = Depends(require_admin), session: Session = Depends(get_db)) -> LoginOut:
    user = session.get(AdminUser, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return LoginOut(username=user.username)


@router.put("/password", dependencies=[Depends(require_csrf)])
def change_password(payload: PasswordChangeIn, request: Request, response: Response, user_id: int = Depends(require_admin),
                    session: Session = Depends(get_db)) -> dict[str, str]:
    """Change the password, end every other session, and keep this one signed in with a fresh token."""
    bucket = f"password-fail:{client_ip(request)}"
    if is_limited(bucket, limit=FAILURES_PER_IP, window=LOGIN_WINDOW):
        raise HTTPException(status_code=429, detail="Too many failed attempts. Please try again later.")
    user = session.get(AdminUser, user_id)
    if user is None or not verify_password(payload.current_password, user.password_hash):
        record(bucket, window=LOGIN_WINDOW)
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    user.session_version += 1
    session.commit()
    set_session_cookie(response, user.id, user.session_version)
    return {"detail": "Password updated"}
