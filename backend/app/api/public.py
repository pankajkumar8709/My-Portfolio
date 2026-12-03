import hashlib
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.db import get_db
from app.core.ratelimit import client_ip, enforce_limit
from app.models import (
    Achievement,
    ActivityLog,
    Certification,
    ContactMessage,
    Education,
    Experience,
    IntegrationState,
    Profile,
    Project,
    Skill,
    SkillCategory,
)
from app.schemas.common import (
    AchievementOut,
    ActivityOut,
    CertificationOut,
    ContactIn,
    EducationOut,
    ExperienceOut,
    ProfileOut,
    ProjectDetail,
    ProjectOut,
    SkillCategoryOut,
    StatsOut,
)
from app.services.notify import send_contact_email
from app.services.streaks import build_heatmap, calculate_streaks

router = APIRouter(prefix="/api")
INDIA = ZoneInfo("Asia/Kolkata")


def today_india() -> date:
    return datetime.now(INDIA).date()


SOURCES = ("github", "leetcode")

@router.get("/health")
def health(session: Session = Depends(get_db)) -> dict[str, str]:
    """Liveness and readiness: 503 when the database cannot be queried."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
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


@router.get("/experience", response_model=list[ExperienceOut])
def get_experience(session: Session = Depends(get_db)) -> list[Experience]:
    """Visible experience entries, or nothing at all while the section is switched off in the admin."""
    profile = session.get(Profile, 1)
    if profile is None or not profile.show_experience:
        return []
    return list(session.scalars(select(Experience).where(Experience.is_visible.is_(True)).order_by(Experience.sort_order)).all())


@router.get("/stats", response_model=StatsOut)
def get_stats(session: Session = Depends(get_db)) -> StatsOut:
    def visible(model: type[Project] | type[Achievement] | type[Certification]) -> int:
        return session.scalar(select(func.count()).select_from(model).where(model.is_visible.is_(True))) or 0

    return StatsOut(projects_count=visible(Project), achievements_count=visible(Achievement), certifications_count=visible(Certification))


def available_years(stats: dict[str, object], counts: dict[date, int], today: date) -> list[int]:
    """Every calendar year from the account's first year to now, newest first."""
    first = stats.get("first_year")
    candidates = [first] if isinstance(first, int) else []
    if counts:
        candidates.append(min(counts).year)
    start = min(candidates, default=today.year)
    return list(range(today.year, start - 1, -1))


@router.get("/activity/{source}", response_model=ActivityOut)
def get_activity(source: str, year: int | None = None, session: Session = Depends(get_db)) -> ActivityOut:
    """Activity for one source: the last 365 days by default, or one calendar year with ?year=YYYY."""
    if source not in SOURCES:
        raise HTTPException(status_code=404, detail="Unknown activity source")
    today = today_india()
    counts: dict[date, int] = {}
    for row in session.scalars(select(ActivityLog).where(ActivityLog.source == source)):
        counts[row.date] = counts.get(row.date, 0) + row.count
    state = session.get(IntegrationState, source)
    stored = dict(state.stats) if state and isinstance(state.stats, dict) else {}
    years = available_years(stored, counts, today)
    per_year = stored.pop("years", {})
    if year is None:
        start, end = today - timedelta(days=364), today
        stats = stored
    elif year in years:
        start, end = date(year, 1, 1), date(year, 12, 31)
        year_stats = per_year.get(str(year), {}) if isinstance(per_year, dict) else {}
        # GitHub keeps a summary per year; LeetCode's solved counts are all-time either way.
        stats = {**stored, **year_stats} if source == "github" else stored
        if source == "github" and not year_stats:
            stats = {key: value for key, value in stats.items() if key in ("since", "first_year")}
    else:
        raise HTTPException(status_code=404, detail="No activity for that year")
    last_counted = min(end, today)
    period = {day: count for day, count in counts.items() if start <= day <= last_counted}
    current = calculate_streaks(set(counts), today)[0]
    _, longest, active_days = calculate_streaks(set(period), last_counted)
    return ActivityOut(
        source=source,
        username=state.username if state else "",
        synced=bool(state and state.last_success_at),
        last_synced_at=state.last_success_at if state else None,
        year=year,
        years=years,
        start=start,
        end=end,
        items=build_heatmap(counts, start, end, today),
        current_streak=current,
        longest_streak=longest,
        total_active_days=active_days,
        total_count=sum(period.values()),
        stats=stats,
    )

@router.post("/contact")
def submit_contact(payload: ContactIn, request: Request, background: BackgroundTasks, session: Session = Depends(get_db)) -> dict[str, str]:
    enforce_limit(request, key="contact", limit=3, window=timedelta(hours=1))
    if payload.website:
        return {"detail": "Thanks, your message was sent"}
    address_hash = hashlib.sha256(client_ip(request).encode("utf-8")).hexdigest()
    session.add(ContactMessage(name=payload.name, email=str(payload.email), message=payload.message, ip_hash=address_hash))
    session.commit()
    profile = session.get(Profile, 1)
    recipient = get_settings().notify_email or (profile.email if profile else "")
    background.add_task(send_contact_email, recipient, payload.name, str(payload.email), payload.message)
    return {"detail": "Thanks, your message was sent"}
