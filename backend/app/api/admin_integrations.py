from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_csrf
from app.core.db import get_db
from app.core.ratelimit import enforce_limit
from app.models import ActivityLog, IntegrationState
from app.schemas.common import IntegrationOut
from app.services.sync_runner import SOURCES, run_sync, username_for

router = APIRouter(prefix="/api/admin/integrations")


def describe(session: Session, source: str) -> IntegrationOut:
    state = session.get(IntegrationState, source)
    active_days = session.scalar(select(func.count(func.distinct(ActivityLog.date))).where(ActivityLog.source == source)) or 0
    return IntegrationOut(
        source=source,
        username=username_for(source),
        configured=bool(username_for(source)),
        active_days=active_days,
        ok=state.ok if state else None,
        message=state.message if state else None,
        last_attempt_at=state.last_attempt_at if state else None,
        last_success_at=state.last_success_at if state else None,
        stats=state.stats if state else {},
    )


@router.get("", response_model=list[IntegrationOut])
def list_integrations(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[IntegrationOut]:
    return [describe(session, source) for source in SOURCES]


@router.post("/{source}/sync", response_model=IntegrationOut, dependencies=[Depends(require_csrf)])
async def sync_now(source: str, request: Request, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> IntegrationOut:
    if source not in SOURCES:
        raise HTTPException(status_code=404, detail="Unknown integration")
    enforce_limit(request, key=f"sync-{source}", limit=6, window=timedelta(minutes=10))
    await run_sync(session, source)
    return describe(session, source)