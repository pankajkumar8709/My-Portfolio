from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from threading import Lock

from fastapi import HTTPException, Request

_WINDOWS: dict[str, deque[datetime]] = defaultdict(deque)
_LOCK = Lock()


def client_ip(request: Request) -> str:
    return request.client.host if request.client is not None else "unknown"


def enforce_limit(request: Request, *, key: str, limit: int, window: timedelta) -> None:
    now = datetime.now(UTC)
    bucket_key = f"{key}:{client_ip(request)}"
    with _LOCK:
        events = _WINDOWS[bucket_key]
        cutoff = now - window
        while events and events[0] <= cutoff:
            events.popleft()
        if len(events) >= limit:
            raise HTTPException(status_code=429, detail="Too many requests. Please try again later.")
        events.append(now)
