import hashlib
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.db import get_db
from app.core.ratelimit import client_ip, enforce_limit
from app.models import (
    Achievement,
    ActivityLog,
    Certification,
    ContactMessage,
    Education,
    Profile,
    Project,
    Skill,
    SkillCategory,
)
from app.schemas.common import (
    AchievementOut,
    CertificationOut,
    ContactIn,
    EducationOut,
    HeatmapOut,
    ProfileOut,
    ProjectDetail,
    ProjectOut,
    SkillCategoryOut,
    StatsOut,
)
from app.services.streaks import build_heatmap, calculate_streaks

router = APIRouter(prefix="/api")
INDIA = ZoneInfo("Asia/Kolkata")


def today_india() -> date:
    return datetime.now(INDIA).date()


def activity_metrics(session: Session, today: date) -> tuple[int, int, int, list[dict[str, date | int]]]:
    rows = session.scalars(select(ActivityLog)).all()
    active_dates = {row.date for row in rows}
    current, longest, total = calculate_streaks(active_dates, today)
    counts: dict[date, int] = {}
    for row in rows:
        counts[row.date] = counts.get(row.date, 0) + row.count
    return current, longest, total, build_heatmap(counts, today)


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/profile", response_model=ProfileOut)
def get_profile(session: Session = Depends(get_db)) -> Profile:
    profile = session.get(Profile, 1)
    if profile is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.get("/skills", response_model=list[SkillCategoryOut])
def get_skills(session: Session = Depends(get_db)) -> list[SkillCategory]:
    return list(session.scalars(select(SkillCategory).options(selectinload(SkillCategory.skills.and_(Skill.is_visible.is_(True)))).order_by(SkillCategory.sort_order)).all())


@router.get("/projects", response_model=list[ProjectOut])
def get_projects(session: Session = Depends(get_db)) -> list[Project]:
    return list(session.scalars(select(Project).where(Project.is_visible.is_(True)).order_by(Project.is_featured.desc(), Project.sort_order)).all())


@router.get("/projects/{slug}", response_model=ProjectDetail)
def get_project(slug: str, session: Session = Depends(get_db)) -> Project:
    project = session.scalar(select(Project).where(Project.slug == slug, Project.is_visible.is_(True)))
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/achievements", response_model=list[AchievementOut])
def get_achievements(session: Session = Depends(get_db)) -> list[Achievement]:
    return list(session.scalars(select(Achievement).where(Achievement.is_visible.is_(True)).order_by(Achievement.is_featured.desc(), Achievement.date.desc().nullslast(), Achievement.sort_order)).all())


@router.get("/certifications", response_model=list[CertificationOut])
def get_certifications(session: Session = Depends(get_db)) -> list[Certification]:
    return list(session.scalars(select(Certification).where(Certification.is_visible.is_(True)).order_by(Certification.sort_order)).all())


@router.get("/education", response_model=list[EducationOut])
def get_education(session: Session = Depends(get_db)) -> list[Education]:
    return list(session.scalars(select(Education).order_by(Education.end_year.desc())).all())


@router.get("/stats", response_model=StatsOut)
def get_stats(session: Session = Depends(get_db)) -> StatsOut:
    current, longest, total, _ = activity_metrics(session, today_india())
    return StatsOut(projects_count=session.scalar(select(func.count()).select_from(Project).where(Project.is_visible.is_(True))) or 0,
                    achievements_count=session.scalar(select(func.count()).select_from(Achievement).where(Achievement.is_visible.is_(True))) or 0,
                    certifications_count=session.scalar(select(func.count()).select_from(Certification).where(Certification.is_visible.is_(True))) or 0,
                    current_streak=current, longest_streak=longest, total_active_days=total)


@router.get("/streaks/heatmap", response_model=HeatmapOut)
def get_heatmap(session: Session = Depends(get_db)) -> HeatmapOut:
    current, longest, total, items = activity_metrics(session, today_india())
    return HeatmapOut(items=items, current_streak=current, longest_streak=longest, total_active_days=total)


@router.post("/contact")
def submit_contact(payload: ContactIn, request: Request, session: Session = Depends(get_db)) -> dict[str, str]:
    enforce_limit(request, key="contact", limit=3, window=timedelta(hours=1))
    if payload.website:
        return {"detail": "Thanks, your message was sent"}
    address_hash = hashlib.sha256(client_ip(request).encode("utf-8")).hexdigest()
    session.add(ContactMessage(name=payload.name, email=str(payload.email), message=payload.message, ip_hash=address_hash))
    session.commit()
    return {"detail": "Thanks, your message was sent"}
