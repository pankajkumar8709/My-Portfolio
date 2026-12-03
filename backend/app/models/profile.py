from sqlalchemy import JSON, Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.base import TimestampMixin


class Profile(TimestampMixin, Base):
    __tablename__ = "profile"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    headline: Mapped[str] = mapped_column(String(200), nullable=False)
    subheadline: Mapped[str] = mapped_column(String(300), nullable=False)
    typed_titles: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    about_md: Mapped[str] = mapped_column(Text, default="", nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    github_url: Mapped[str] = mapped_column(String(500), nullable=False)
    linkedin_url: Mapped[str] = mapped_column(String(500), nullable=False)
    photo_path: Mapped[str | None] = mapped_column(String(500))
    resume_path: Mapped[str | None] = mapped_column(String(500))
    open_to_work: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Off until there is real experience to show. Controlled from Admin > Experience.
    show_experience: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0", nullable=False)
    meta_title: Mapped[str] = mapped_column(String(200), nullable=False)
    meta_description: Mapped[str] = mapped_column(String(500), nullable=False)
