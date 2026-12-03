"""In-memory sliding-window rate limits.

State lives in this process, so it resets on restart (and whenever Render's free instance sleeps)
and is not shared between workers. The app runs a single worker for this reason.
"""
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from threading import Lock

from fastapi import HTTPException, Request

from app.core.config import get_settings

_WINDOWS: dict[str, deque[datetime]] = defaultdict(deque)
_LOCK = Lock()
# Buckets untouched for longer than this are dropped. Must exceed the longest window in use.
_MAX_WINDOW = timedelta(hours=24)
_SWEEP_EVERY = 500
_calls = 0


def client_ip(request: Request) -> str:
    """Return the caller address.

    With CLIENT_IP_HEADER (e.g. Vercel's x-real-ip) that header is used; the origin-secret check in
    main.py guarantees such requests came through the proxy. Otherwise X-Forwarded-For is honoured
    only for TRUSTED_PROXY_COUNT trusted proxies.
    """
    settings = get_settings()
    if settings.client_ip_header:
        value = request.headers.get(settings.client_ip_header, "").split(",")[0].strip()
        if value:
            return value
    proxies = settings.trusted_proxy_count
    forwarded = request.headers.get("x-forwarded-for", "")
    if proxies > 0 and forwarded:
        hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
        if len(hops) >= proxies:
            return hops[-proxies]
    return request.client.host if request.client is not None else "unknown"


def _too_many() -> HTTPException:
    return HTTPException(status_code=429, detail="Too many requests. Please try again later.")


def _sweep(now: datetime) -> None:
    """Drop buckets whose newest event is older than the longest window. Caller holds _LOCK."""
    global _calls
    _calls += 1
    if _calls % _SWEEP_EVERY:
        return
    cutoff = now - _MAX_WINDOW
    for key in [key for key, events in _WINDOWS.items() if not events or events[-1] <= cutoff]:
        del _WINDOWS[key]


def _events(bucket: str, now: datetime, window: timedelta) -> deque[datetime]:
    events = _WINDOWS[bucket]
    cutoff = now - window
    while events and events[0] <= cutoff:
        events.popleft()
    return events


def is_limited(bucket: str, *, limit: int, window: timedelta) -> bool:
    """True when `bucket` already has `limit` events in the window. Does not record an event."""
    now = datetime.now(UTC)
    with _LOCK:
        _sweep(now)
        limited = len(_events(bucket, now, window)) >= limit
        if not _WINDOWS[bucket]:
            del _WINDOWS[bucket]
        return limited


def record(bucket: str, *, window: timedelta) -> None:
    """Record one event in `bucket`."""
    now = datetime.now(UTC)
    with _LOCK:
        _events(bucket, now, window).append(now)


def enforce_limit(request: Request, *, key: str, limit: int, window: timedelta) -> None:
    """Count this request against `key` for the caller's IP and raise 429 once the limit is reached."""
    bucket = f"{key}:{client_ip(request)}"
    now = datetime.now(UTC)
    with _LOCK:
        _sweep(now)
        events = _events(bucket, now, window)
        if len(events) >= limit:
            raise _too_many()
        events.append(now)


def reset_all() -> None:
    """Clear every bucket. For tests."""
    with _LOCK:
        _WINDOWS.clear()
