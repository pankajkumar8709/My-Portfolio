import json
from datetime import UTC, date, datetime
from typing import TypeVar

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import require_admin, require_csrf
from app.core.db import get_db
from app.models import (
    Achievement,
    Certification,
    ContactMessage,
    Education,
    Experience,
    Profile,
    Project,
    Skill,
    SkillCategory,
)
from app.schemas.common import ReorderIn

router = APIRouter(prefix="/api/admin")
ResourceModel = TypeVar("ResourceModel", Project, Skill, SkillCategory, Achievement, Certification, Education, Experience)


def serialize(row: object) -> dict[str, object]:
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}


@router.get("/profile")
def admin_profile(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, object]:
    profile = session.get(Profile, 1)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return serialize(profile)


@router.get("/projects")
def admin_projects(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    return [serialize(row) for row in session.scalars(select(Project).order_by(Project.sort_order)).all()]


@router.get("/skills")
def admin_skills(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    return [serialize(row) for row in session.scalars(select(Skill).order_by(Skill.sort_order)).all()]


@router.get("/skill-categories")
def admin_skill_categories(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    categories = session.scalars(select(SkillCategory).options(selectinload(SkillCategory.skills.and_(Skill.is_visible.is_(True)))).order_by(SkillCategory.sort_order)).all()
    return [serialize(row) | {"skills": [serialize(skill) for skill in row.skills]} for row in categories]


@router.get("/achievements")
def admin_achievements(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    return [serialize(row) for row in session.scalars(select(Achievement).order_by(Achievement.sort_order)).all()]


@router.get("/certifications")
def admin_certifications(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    return [serialize(row) for row in session.scalars(select(Certification).order_by(Certification.sort_order)).all()]


@router.get("/education")
def admin_education(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    return [serialize(row) for row in session.scalars(select(Education).order_by(Education.sort_order)).all()]


@router.get("/experience")
def admin_experience(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    return [serialize(row) for row in session.scalars(select(Experience).order_by(Experience.sort_order)).all()]


@router.put("/{resource}/reorder", dependencies=[Depends(require_csrf)])
def reorder_resource(resource: str, payload: ReorderIn, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, str]:
    mapping: dict[str, type[ResourceModel]] = {"projects": Project, "skills": Skill, "skill-categories": SkillCategory,
                                                "achievements": Achievement, "certifications": Certification, "education": Education,
                                                "experience": Experience}
    model = mapping.get(resource)
    if model is None:
        raise HTTPException(status_code=404, detail="Resource not found")
    if len(set(payload.ids)) != len(payload.ids):
        raise HTTPException(status_code=400, detail="Every reordered id must be unique")
    rows = {row.id: row for row in session.scalars(select(model).where(model.id.in_(payload.ids))).all()}
    if set(rows) != set(payload.ids):
        raise HTTPException(status_code=400, detail="Every reordered id must exist")
    for index, item_id in enumerate(payload.ids):
        rows[item_id].sort_order = index
    session.commit()
    return {"detail": "Order updated"}


@router.get("/messages")
def list_messages(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> list[dict[str, object]]:
    rows = session.scalars(select(ContactMessage).order_by(ContactMessage.created_at.desc())).all()
    return [{"id": row.id, "name": row.name, "email": row.email, "message": row.message, "is_read": row.is_read,
             "created_at": row.created_at.isoformat()} for row in rows]


@router.get("/export")
def export_backup(_: int = Depends(require_admin), session: Session = Depends(get_db)) -> Response:
    models = [Profile, SkillCategory, Skill, Project, Achievement, Certification, Education, Experience]
    backup: dict[str, list[dict[str, object]]] = {}
    for model in models:
        backup[model.__tablename__] = [{column.name: value.isoformat() if isinstance(value, (date, datetime)) else value
                                         for column in model.__table__.columns
                                         for value in [getattr(row, column.name)]} for row in session.scalars(select(model)).all()]
    output = json.dumps(backup, ensure_ascii=False, indent=2, default=str)
    filename = f"portfolio-backup-{datetime.now(UTC).date().isoformat()}.json"
    return Response(content=output, media_type="application/json", headers={"Content-Disposition": f'attachment; filename="{filename}"'})
