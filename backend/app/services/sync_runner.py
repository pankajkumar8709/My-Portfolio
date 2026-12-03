import asyncio
import logging
from datetime import UTC, datetime

import httpx
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import ActivityLog, IntegrationState
from app.services.activity_store import SyncError
from app.services.github_sync import sync_github
from app.services.leetcode_sync import sync_leetcode

logger = logging.getLogger(__name__)
SOURCES = ("github", "leetcode")
_LOCKS = {source: asyncio.Lock() for source in SOURCES}


def username_for(source: str) -> str:
    settings = get_settings()
    return settings.github_username if source == "github" else settings.leetcode_username


def get_state(session: Session, source: str) -> IntegrationState:
    state = session.get(IntegrationState, source)
    if state is None:
        state = IntegrationState(source=source, username=username_for(source), stats={})
        session.add(state)
    return state


async def run_sync(session: Session, source: str, transport: httpx.AsyncBaseTransport | None = None) -> IntegrationState:
    """Run one sync and record the outcome. Never raises: a failure keeps the previously stored data."""
    if source not in SOURCES:
        raise ValueError(f"Unknown source: {source}")
    async with _LOCKS[source]:
        state = get_state(session, source)
        first_run = state.last_success_at is None
        now = datetime.now(UTC)
        try:
            if source == "github":
                previous = state.stats.get("years") if isinstance(state.stats, dict) else None
                _, stats = await sync_github(
                    session, full_history=first_run, previous_years=previous if isinstance(previous, dict) else None, transport=transport,
                )
            else:
                _, stats = await sync_leetcode(session, transport=transport)
            stored = session.scalar(select(func.count(func.distinct(ActivityLog.date))).where(ActivityLog.source == source)) or 0
            state.ok, state.message = True, f"{stored} active days stored"
            state.last_success_at, state.stats = now, stats
        except (SyncError, httpx.HTTPError, SQLAlchemyError, ValueError, KeyError, TypeError) as error:
            session.rollback()
            state = get_state(session, source)
            state.ok = False
            state.message = (str(error) or type(error).__name__)[:500]
            logger.warning("%s sync failed: %s", source, state.message)
        state.username = username_for(source)
        state.last_attempt_at = now
        session.commit()
        return state


async def run_all(session: Session) -> None:
    for source in SOURCES:
        await run_sync(session, source)