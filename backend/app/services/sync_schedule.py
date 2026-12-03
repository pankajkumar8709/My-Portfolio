import asyncio

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.services.sync_runner import SOURCES, run_sync

STARTUP_DELAY_SECONDS = 30


async def sync_loop() -> None:
    """Keep the GitHub and LeetCode activity current without manual clicks."""
    interval = get_settings().github_sync_hours * 3600
    await asyncio.sleep(STARTUP_DELAY_SECONDS)
    while True:
        for source in SOURCES:
            with SessionLocal() as session:
                await run_sync(session, source)  # records failures itself
        await asyncio.sleep(interval)