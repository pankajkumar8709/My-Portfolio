"""Keep GitHub and LeetCode activity current.

Render's free plan stops the app after 15 idle minutes, so a fixed "every N hours" timer would rarely
fire. Instead the app checks how old each source's data is: shortly after every start, and then once an
hour while it stays awake. A daily scheduled GitHub Action (POST /api/internal/sync) wakes the app and
forces a refresh, which also keeps the Supabase project active.
"""
import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.models import IntegrationState
from app.services.sync_runner import SOURCES, run_sync

STARTUP_DELAY_SECONDS = 30
CHECK_EVERY_SECONDS = 3600


def as_utc(moment: datetime) -> datetime:
    """SQLite returns naive datetimes, Postgres aware ones; compare both as UTC."""
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def is_stale(session: Session, source: str, max_age: timedelta, now: datetime | None = None) -> bool:
    state = session.get(IntegrationState, source)
    if state is None or state.last_success_at is None:
        return True
    return (now or datetime.now(UTC)) - as_utc(state.last_success_at) >= max_age


async def sync_stale_sources(max_age: timedelta) -> list[str]:
    """Sync every source whose last success is older than max_age. Returns the sources it synced."""
    synced = []
    for source in SOURCES:
        with SessionLocal() as session:
            if is_stale(session, source, max_age):
                await run_sync(session, source)  # records failures itself
                synced.append(source)
    return synced


async def sync_loop() -> None:
    max_age = timedelta(hours=get_settings().github_sync_hours)
    await asyncio.sleep(STARTUP_DELAY_SECONDS)
    while True:
        await sync_stale_sources(max_age)
        await asyncio.sleep(min(CHECK_EVERY_SECONDS, max_age.total_seconds()))
