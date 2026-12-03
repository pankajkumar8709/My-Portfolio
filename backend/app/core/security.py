from datetime import UTC, datetime, timedelta
from typing import cast

import bcrypt
import jwt
from fastapi import HTTPException, Request, Response, status

from app.core.config import get_settings

COOKIE_NAME = "portfolio_session"
COOKIE_MAX_AGE = 12 * 60 * 60

# Compared against when the username does not exist, so a wrong username takes as long as a wrong password.
_DUMMY_HASH = bcrypt.hashpw(b"timing-equaliser", bcrypt.gensalt()).decode("utf-8")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str | None) -> bool:
    """Check a password. Pass None for an unknown user to spend the same time and return False."""
    try:
        matches = bcrypt.checkpw(password.encode("utf-8"), (password_hash or _DUMMY_HASH).encode("utf-8"))
    except ValueError:
        return False
    return matches and password_hash is not None


def create_access_token(user_id: int, session_version: int = 0) -> str:
    """Session token. `ver` must match AdminUser.session_version, so bumping that ends every session."""
    now = datetime.now(UTC)
    payload = {"sub": str(user_id), "ver": session_version, "iat": now, "exp": now + timedelta(seconds=COOKIE_MAX_AGE)}
    return jwt.encode(payload, get_settings().jwt_secret, algorithm="HS256")


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")


def read_session(request: Request) -> tuple[int, int]:
    """Return (user id, session version) from the session cookie, or raise 401."""
    token = request.cookies.get(COOKIE_NAME)
    if token is None:
        raise _unauthorized()
    try:
        payload = cast(dict[str, object], jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"]))
    except jwt.PyJWTError:
        raise _unauthorized() from None
    subject, version = payload.get("sub"), payload.get("ver", 0)
    if not isinstance(subject, str) or not subject.isdigit() or not isinstance(version, int):
        raise _unauthorized()
    return int(subject), version


def set_session_cookie(response: Response, user_id: int, session_version: int) -> None:
    response.set_cookie(COOKIE_NAME, create_access_token(user_id, session_version), max_age=COOKIE_MAX_AGE,
                        httponly=True, secure=get_settings().cookie_secure, samesite="lax", path="/")


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=get_settings().cookie_secure, samesite="lax")
