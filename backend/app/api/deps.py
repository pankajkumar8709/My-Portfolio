from fastapi import Depends, HTTPException, Request, status

from app.core.security import current_admin_id


def require_admin(request: Request) -> int:
    return current_admin_id(request)


def validate_csrf_header(request: Request) -> None:
    if request.headers.get("X-Requested-With") != "portfolio-admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Missing CSRF protection header")


def require_csrf(request: Request, _: int = Depends(require_admin)) -> None:
    validate_csrf_header(request)
