from typing import TypeVar

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import require_admin, require_csrf
from app.core.db import get_db
from app.models import (
    Achievement,
    Certification,
    Education,
    Experience,
    Profile,
    Project,
    Skill,
    SkillCategory,
)
from app.schemas.admin import (
    AchievementInput,
    CategoryInput,
    CertificationInput,
    EducationInput,
    ExperienceInput,
    ProfileUpdate,
    ProjectInput,
    SectionVisibilityInput,
    SkillInput,
)
from app.services.slugs import unique_project_slug

router = APIRouter(prefix="/api/admin")
ModelT = TypeVar("ModelT", SkillCategory, Skill, Project, Achievement, Certification, Education, Experience)
PayloadT = TypeVar("PayloadT", bound=BaseModel)


def serialize(row: object) -> dict[str, object]:
    return {column.name: getattr(row, column.name) for column in row.__table__.columns}


def resource_router(path: str, model: type[ModelT], schema: type[PayloadT]) -> APIRouter:
    routes = APIRouter(prefix=f"/{path}")
    if schema is CategoryInput:
        routes = APIRouter(prefix="/skill-categories")

    @routes.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
    def create(payload: schema, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, object]:
        values = payload.model_dump()
        if model is Project:
            values["slug"] = unique_project_slug(str(values["title"]), session)
        if model is SkillCategory:
            values.pop("sort_order", None)
        row = model(**values)
        session.add(row)
        session.commit()
        session.refresh(row)
        return serialize(row)

    @routes.put("/{item_id}", dependencies=[Depends(require_csrf)])
    def update(item_id: int, payload: schema, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, object]:
        row = session.get(model, item_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Item not found")
        values = payload.model_dump()
        if model is Project:
            row.title = str(values.pop("title"))
            row.slug = unique_project_slug(row.title, session, excluding_id=item_id)
        if model is SkillCategory:
            values.pop("sort_order", None)
        for key, value in values.items():
            setattr(row, key, value)
        session.commit()
        session.refresh(row)
        return serialize(row)

    @routes.delete("/{item_id}", dependencies=[Depends(require_csrf)])
    def delete(item_id: int, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, str]:
        row = session.get(model, item_id)
        if row is None:
            raise HTTPException(status_code=404, detail="Item not found")
        session.delete(row)
        session.commit()
        return {"detail": "Item deleted"}

    return routes


@router.put("/profile", dependencies=[Depends(require_csrf)])
def update_profile(payload: ProfileUpdate, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, object]:
    profile = session.get(Profile, 1)
    if profile is None:
        profile = Profile(id=1, **payload.model_dump())
        session.add(profile)
    else:
        for key, value in payload.model_dump().items():
            setattr(profile, key, value)
    session.commit()
    session.refresh(profile)
    return serialize(profile)


@router.put("/sections/experience", dependencies=[Depends(require_csrf)])
def set_experience_visibility(payload: SectionVisibilityInput, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, bool]:
    """Show or hide the whole Experience section on the public site."""
    profile = session.get(Profile, 1)
    if profile is None:
        raise HTTPException(status_code=404, detail="Set up the profile first")
    profile.show_experience = payload.visible
    session.commit()
    return {"visible": profile.show_experience}


category_routes = APIRouter(prefix="/skill-categories")


@category_routes.post("", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def create_category(payload: CategoryInput, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, object]:
    row = SkillCategory(name=payload.name, sort_order=payload.sort_order)
    session.add(row)
    session.commit()
    session.refresh(row)
    return serialize(row)


@category_routes.put("/{item_id}", dependencies=[Depends(require_csrf)])
def update_category(item_id: int, payload: CategoryInput, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, object]:
    row = session.get(SkillCategory, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    row.name = payload.name
    session.commit()
    session.refresh(row)
    return serialize(row)


@category_routes.delete("/{item_id}", dependencies=[Depends(require_csrf)])
def delete_category(item_id: int, _: int = Depends(require_admin), session: Session = Depends(get_db)) -> dict[str, str]:
    row = session.get(SkillCategory, item_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Item not found")
    session.delete(row)
    session.commit()
    return {"detail": "Category and its skills deleted"}


router.include_router(category_routes)
router.include_router(resource_router("skills", Skill, SkillInput))
router.include_router(resource_router("projects", Project, ProjectInput))
router.include_router(resource_router("achievements", Achievement, AchievementInput))
router.include_router(resource_router("certifications", Certification, CertificationInput))
router.include_router(resource_router("education", Education, EducationInput))
router.include_router(resource_router("experience", Experience, ExperienceInput))
