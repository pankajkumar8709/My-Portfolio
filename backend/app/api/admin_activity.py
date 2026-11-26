from datetime import date

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_csrf
from app.core.db import get_db
from app.models import ActivityLog
from app.schemas.common import ActivityIn, GitHubSyncOut
from app.services.github_sync import sync_github_activity

router = APIRouter(prefix="/api/admin/activity")


@router.get("")
def list_activity(from_date: date | None = None, to: date | None = None, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    statement = select(ActivityLog).order_by(ActivityLog.date.desc())
    if from_date is not None:
        statement = statement.where(ActivityLog.date >= from_date)
    if to is not None:
        statement = statement.where(ActivityLog.date <= to)
    return [{"id": row.id, "date": row.date, "category": row.category, "count": row.count, "note": row.note, "source": row.source}
            for row in session.scalars(statement.limit(1000)).all()]


@router.post("", dependencies=[Depends(require_csrf)])
def add_activity(payload: ActivityIn, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, object]:
    row = session.scalar(select(ActivityLog).where(ActivityLog.date == payload.date, ActivityLog.category == payload.category, ActivityLog.source == "manual"))
    if row is None:
        row = ActivityLog(**payload.model_dump(), source="manual")
        session.add(row)
    else:
        row.count += payload.count
        if payload.note:
            row.note = payload.note
    session.commit()
    session.refresh(row)
    return {"id": row.id, "date": row.date, "category": row.category, "count": row.count, "note": row.note, "source": row.source}


@router.delete("/{item_id}", dependencies=[Depends(require_csrf)])
def delete_activity(item_id: int, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, str]:
    row = session.get(ActivityLog, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Activity not found")
    session.delete(row)
    session.commit()
    return {"detail": "Activity deleted"}


@router.post("/sync-github", response_model=GitHubSyncOut, dependencies=[Depends(require_csrf)])
async def github_sync(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> GitHubSyncOut:
    try:
        return GitHubSyncOut(days_updated=await sync_github_activity(session))
    except (httpx.HTTPError, ValueError) as error:
        session.rollback()
        raise HTTPException(status_code=502, detail=f"GitHub activity sync failed: {error}") from None
