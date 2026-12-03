import re
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProfileOut(ORMModel):
    id: int
    full_name: str
    headline: str
    subheadline: str
    typed_titles: list[str]
    about_md: str
    email: str
    location: str
    github_url: str
    linkedin_url: str
    photo_path: str | None
    resume_path: str | None
    open_to_work: bool
    show_experience: bool
    meta_title: str
    meta_description: str


class SkillOut(ORMModel):
    id: int
    category_id: int
    name: str
    icon_key: str | None
    level: int | None
    is_visible: bool
    sort_order: int


class SkillCategoryOut(ORMModel):
    id: int
    name: str
    sort_order: int
    skills: list[SkillOut]


class ProjectOut(ORMModel):
    id: int
    slug: str
    title: str
    tagline: str
    tech_stack: list[str]
    github_url: str | None
    live_url: str | None
    demo_video_url: str | None
    cover_image: str | None
    status: Literal["completed", "in_progress"]
    start_date: date | None
    end_date: date | None
    is_featured: bool
    is_visible: bool
    sort_order: int


class ProjectDetail(ProjectOut):
    problem: str | None
    solution: str | None
    how_it_works_md: str | None
    features: list[str]
    challenges: str | None
    results: str | None
    screenshots: list[str]


class AchievementOut(ORMModel):
    id: int
    title: str
    description: str | None
    category: str
    date: date | None
    link_url: str | None
    image_path: str | None
    icon_key: str | None
    is_featured: bool
    is_visible: bool
    sort_order: int


class CertificationOut(ORMModel):
    id: int
    title: str
    issuer: str | None
    issue_date: date | None
    credential_url: str | None
    image_path: str | None
    is_visible: bool
    sort_order: int


class EducationOut(ORMModel):
    id: int
    degree: str
    institute: str
    location: str
    board_or_university: str
    end_year: int
    score_text: str
    sort_order: int


class StatsOut(BaseModel):
    projects_count: int
    achievements_count: int
    certifications_count: int


class HeatmapDay(BaseModel):
    date: date
    count: int
    level: int
    future: bool = False


class ActivityOut(BaseModel):
    source: str
    username: str
    synced: bool
    last_synced_at: datetime | None
    year: int | None
    years: list[int]
    start: date
    end: date
    items: list[HeatmapDay]
    current_streak: int
    longest_streak: int
    total_active_days: int
    total_count: int
    stats: dict[str, object]


class IntegrationOut(BaseModel):
    source: str
    username: str
    configured: bool
    active_days: int
    ok: bool | None
    message: str | None
    last_attempt_at: datetime | None
    last_success_at: datetime | None
    stats: dict[str, object]

class ExperienceOut(ORMModel):
    id: int
    role: str
    company: str
    company_url: str | None
    employment_type: str
    location: str | None
    start_date: date
    end_date: date | None
    is_current: bool
    summary: str | None
    highlights: list[str]
    tech_stack: list[str]
    logo_path: str | None


class ContactIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=3, max_length=320)
    message: str = Field(min_length=10, max_length=2000)
    website: str = ""

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value


class LoginIn(BaseModel):
    username: str
    password: str


class LoginOut(BaseModel):
    username: str


class ReorderIn(BaseModel):
    ids: list[int]


class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=12)


class UploadOut(BaseModel):
    path: str


class MessageOut(ORMModel):
    id: int
    name: str
    email: str
    message: str
    is_read: bool
    created_at: str


class GenericOut(BaseModel):
    detail: str
