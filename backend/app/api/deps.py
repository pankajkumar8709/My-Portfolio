from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.security import read_session
from app.models import AdminUser


def require_admin(request: Request, session: Session = Depends(get_db)) -> int:
    """Return the admin id for a valid session. Sessions end when the user's session_version changes."""
    user_id, version = read_session(request)
    user = session.get(AdminUser, user_id)
    if user is None or user.session_version != version:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user_id


def validate_csrf_header(request: Request) -> None:
    if request.headers.get("X-Requested-With") != "portfolio-admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Missing CSRF protection header")


def require_csrf(request: Request, _: int = Depends(require_admin)) -> None:
    validate_csrf_header(request)
