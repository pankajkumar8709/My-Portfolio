"""Endpoints for trusted automation (the scheduled GitHub Action), not for browsers."""
import hmac
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.ratelimit import enforce_limit
from app.services.sync_runner import SOURCES, run_sync

router = APIRouter(prefix="/api/internal", include_in_schema=False)


@router.post("/sync")
async def scheduled_sync(request: Request, x_cron_secret: str = Header(default=""),
                         session: Session = Depends(get_db)) -> dict[str, dict[str, object]]:
    """Refresh GitHub and LeetCode activity. Called daily by .github/workflows/daily-sync.yml.

    Disabled (404) unless CRON_SECRET is set. The call also wakes the free Render instance and counts
    as database activity, which stops Supabase from pausing the free project.
    """
    secret = get_settings().cron_secret
    if not secret:
        raise HTTPException(status_code=404, detail="Not found")
    enforce_limit(request, key="internal-sync", limit=10, window=timedelta(hours=1))
    if not hmac.compare_digest(x_cron_secret.encode(), secret.encode()):
        raise HTTPException(status_code=403, detail="Forbidden")
    results: dict[str, dict[str, object]] = {}
    for source in SOURCES:
        state = await run_sync(session, source)
        results[source] = {"ok": bool(state.ok), "message": state.message}
    return results
