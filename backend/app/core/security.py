from datetime import UTC, datetime, timedelta
from typing import cast

import bcrypt
import jwt
from fastapi import HTTPException, Request, status

from app.core.config import get_settings

COOKIE_NAME = "portfolio_session"
COOKIE_MAX_AGE = 12 * 60 * 60


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int) -> str:
    now = datetime.now(UTC)
    return jwt.encode({"sub": str(user_id), "iat": now, "exp": now + timedelta(seconds=COOKIE_MAX_AGE)}, get_settings().jwt_secret, algorithm="HS256")


def current_admin_id(request: Request) -> int:
    token = request.cookies.get(COOKIE_NAME)
    if token is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = cast(dict[str, object], jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"]))
        subject = payload.get("sub")
        if not isinstance(subject, str):
            raise TypeError("Missing subject")
        return int(subject)
    except (jwt.PyJWTError, ValueError, TypeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated") from None
