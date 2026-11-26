from collections import defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import ActivityLog

INDIA = ZoneInfo("Asia/Kolkata")


async def sync_github_activity(session: Session) -> int:
    settings = get_settings()
    headers = {"Accept": "application/vnd.github+json"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    totals: dict[date, int] = defaultdict(int)
    async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:
        for page in range(1, 4):
            response = await client.get(f"https://api.github.com/users/{settings.github_username}/events/public", params={"per_page": 100, "page": page})
            response.raise_for_status()
            events = response.json()
            if not isinstance(events, list):
                raise httpx.HTTPError("GitHub returned an invalid events response")
            for event in events:
                if not isinstance(event, dict) or event.get("type") != "PushEvent":
                    continue
                payload = event.get("payload")
                created_at = event.get("created_at")
                commits = payload.get("commits") if isinstance(payload, dict) else None
                if not isinstance(created_at, str):
                    continue
                event_date = datetime.fromisoformat(created_at[:-1] + "+00:00" if created_at.endswith("Z") else created_at).astimezone(INDIA).date()
                totals[event_date] += max(1, len(commits)) if isinstance(commits, list) else 1
    for event_date, count in totals.items():
        row = session.scalar(select(ActivityLog).where(ActivityLog.date == event_date, ActivityLog.category == "coding", ActivityLog.source == "github"))
        if row is None:
            session.add(ActivityLog(date=event_date, category="coding", count=count, note=None, source="github"))
        else:
            row.count = count
    session.commit()
    return len(totals)
