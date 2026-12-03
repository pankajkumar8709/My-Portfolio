import re
from collections.abc import Callable
from datetime import date as DateType
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


def web_url(value: str | None) -> str | None:
    """Accept only empty values or http(s) URLs so stored links can never be javascript: or data: URLs."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip()
    if not re.fullmatch(r"https?://[^\s<>\"']+", cleaned, flags=re.IGNORECASE):
        raise ValueError("Enter a full http:// or https:// link")
    return cleaned


def required_web_url(value: str | None) -> str | None:
    result = web_url(value)
    if result is None:
        raise ValueError("This link is required")
    return result


def media_path(value: str | None) -> str | None:
    """Accept only files uploaded through the admin, or http(s) URLs."""
    if value is None or not value.strip():
        return None
    cleaned = value.strip()
    if re.fullmatch(r"/uploads/[A-Za-z0-9._-]+", cleaned):
        return cleaned
    return web_url(cleaned)


def _validate(fields: tuple[str, ...], check: "Callable[[str | None], str | None]") -> "classmethod[Any, Any, Any]":
    def run(value: str | None) -> str | None:
        return check(value)

    return field_validator(*fields)(staticmethod(run))

class ProfileUpdate(BaseModel):
    _urls = _validate(("github_url", "linkedin_url"), required_web_url)
    _media = _validate(("photo_path", "resume_path"), media_path)
    full_name: str = Field(min_length=1, max_length=200)
    headline: str = Field(min_length=1, max_length=200)
    subheadline: str = Field(min_length=1, max_length=300)
    typed_titles: list[str]
    about_md: str
    email: str
    location: str
    github_url: str
    linkedin_url: str
    photo_path: str | None = None
    resume_path: str | None = None
    open_to_work: bool = True
    meta_title: str
    meta_description: str

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address")
        return value


class CategoryInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    sort_order: int = 0


class SkillInput(BaseModel):
    category_id: int
    name: str = Field(min_length=1, max_length=100)
    icon_key: str | None = None
    level: int | None = Field(default=None, ge=1, le=5)
    is_visible: bool = True
    sort_order: int = 0


class ProjectInput(BaseModel):
    _urls = _validate(("github_url", "live_url", "demo_video_url"), web_url)
    _media = _validate(("cover_image",), media_path)

    @field_validator("screenshots")
    @classmethod
    def valid_screenshots(cls, values: list[str]) -> list[str]:
        return [path for path in (media_path(value) for value in values) if path]
    title: str = Field(min_length=1, max_length=200)
    tagline: str = Field(min_length=1, max_length=500)
    problem: str | None = None
    solution: str | None = None
    how_it_works_md: str | None = None
    features: list[str] = Field(default_factory=list)
    challenges: str | None = None
    results: str | None = None
    tech_stack: list[str] = Field(default_factory=list)
    github_url: str | None = None
    live_url: str | None = None
    demo_video_url: str | None = None
    cover_image: str | None = None
    screenshots: list[str] = Field(default_factory=list)
    status: Literal["completed", "in_progress"] = "completed"
    start_date: DateType | None = None
    end_date: DateType | None = None
    is_featured: bool = False
    is_visible: bool = True
    sort_order: int = 0


class AchievementInput(BaseModel):
    _urls = _validate(("link_url",), web_url)
    _media = _validate(("image_path",), media_path)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    category: Literal["hackathon", "competition", "academic", "certification", "other"]
    date: DateType | None = None
    link_url: str | None = None
    image_path: str | None = None
    icon_key: str | None = None
    is_featured: bool = False
    is_visible: bool = True
    sort_order: int = 0


class CertificationInput(BaseModel):
    _urls = _validate(("credential_url",), web_url)
    _media = _validate(("image_path",), media_path)
    title: str = Field(min_length=1, max_length=200)
    issuer: str | None = None
    issue_date: DateType | None = None
    credential_url: str | None = None
    image_path: str | None = None
    is_visible: bool = True
    sort_order: int = 0


class EducationInput(BaseModel):
    degree: str
    institute: str
    location: str
    board_or_university: str
    end_year: int
    score_text: str
    sort_order: int = 0

EmploymentType = Literal["internship", "full_time", "part_time", "contract", "freelance", "research", "volunteer", "other"]


class ExperienceInput(BaseModel):
    _urls = _validate(("company_url",), web_url)
    _media = _validate(("logo_path",), media_path)
    role: str = Field(min_length=1, max_length=200)
    company: str = Field(min_length=1, max_length=200)
    company_url: str | None = None
    employment_type: EmploymentType = "internship"
    location: str | None = Field(default=None, max_length=200)
    start_date: DateType
    end_date: DateType | None = None
    is_current: bool = False
    summary: str | None = None
    highlights: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    logo_path: str | None = None
    is_visible: bool = True
    sort_order: int = 0

    @field_validator("highlights", "tech_stack")
    @classmethod
    def strip_items(cls, values: list[str]) -> list[str]:
        return [value.strip() for value in values if value.strip()]

    @model_validator(mode="after")
    def check_dates(self) -> "ExperienceInput":
        if self.is_current:
            self.end_date = None
        elif self.end_date is None:
            raise ValueError("Add an end date, or tick 'I currently work here'")
        elif self.end_date < self.start_date:
            raise ValueError("End date must be on or after the start date")
        return self


class SectionVisibilityInput(BaseModel):
    visible: bool
