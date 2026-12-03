from datetime import date

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import ActivityLog


class SyncError(Exception):
    """A sync failed in a way worth showing to the site owner."""


def replace_window(session: Session, source: str, category: str, start: date, end: date, counts: dict[date, int]) -> int:
    """Replace one source's rows between start and end (inclusive). Returns the number of active days stored.

    Replacing the whole window removes days that no longer have activity, and makes re-syncs idempotent.
    The caller commits, so a failure later in a sync leaves the previous data untouched.
    """
    session.flush()  # write rows added by an earlier, overlapping window so the delete below sees them
    session.execute(delete(ActivityLog).where(ActivityLog.source == source, ActivityLog.date >= start, ActivityLog.date <= end))
    stored = 0
    for day, count in counts.items():
        if start <= day <= end and count > 0:
            session.add(ActivityLog(date=day, category=category, count=count, note=None, source=source))
            stored += 1
    return stored