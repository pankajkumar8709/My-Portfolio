import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Project


def slugify(title: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return re.sub(r"-+", "-", value)


def unique_project_slug(title: str, session: Session, excluding_id: int | None = None) -> str:
    base = slugify(title) or "project"
    candidate = base
    suffix = 2
    while True:
        query = select(Project.id).where(Project.slug == candidate)
        if excluding_id is not None:
            query = query.where(Project.id != excluding_id)
        if session.scalar(query) is None:
            return candidate
        candidate = f"{base}-{suffix}"
        suffix += 1
