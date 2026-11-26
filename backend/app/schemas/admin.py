import re
from datetime import date as DateType
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ProfileUpdate(BaseModel):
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
