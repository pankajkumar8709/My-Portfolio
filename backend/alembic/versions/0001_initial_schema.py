"""Create initial portfolio schema.

Revision ID: 0001_initial_schema
Revises:
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _timestamps() -> list[sa.Column]:
    return [sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.current_timestamp(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.current_timestamp(), nullable=False)]


def upgrade() -> None:
    op.create_table("admin_users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("username", sa.String(80), unique=True, nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), *_timestamps())
    op.create_table("profile", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("full_name", sa.String(200), nullable=False), sa.Column("headline", sa.String(200), nullable=False), sa.Column("subheadline", sa.String(300), nullable=False), sa.Column("typed_titles", sa.JSON(), nullable=False), sa.Column("about_md", sa.Text(), nullable=False), sa.Column("email", sa.String(320), nullable=False), sa.Column("location", sa.String(200), nullable=False), sa.Column("github_url", sa.String(500), nullable=False), sa.Column("linkedin_url", sa.String(500), nullable=False), sa.Column("photo_path", sa.String(500)), sa.Column("resume_path", sa.String(500)), sa.Column("open_to_work", sa.Boolean(), nullable=False), sa.Column("meta_title", sa.String(200), nullable=False), sa.Column("meta_description", sa.String(500), nullable=False), *_timestamps())
    op.create_table("skill_categories", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(100), unique=True, nullable=False), sa.Column("sort_order", sa.Integer(), nullable=False), *_timestamps())
    op.create_table("skills", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("category_id", sa.Integer(), sa.ForeignKey("skill_categories.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(100), nullable=False), sa.Column("icon_key", sa.String(40)), sa.Column("level", sa.Integer()), sa.Column("is_visible", sa.Boolean(), nullable=False), sa.Column("sort_order", sa.Integer(), nullable=False), *_timestamps())
    op.create_table("projects", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("slug", sa.String(200), unique=True, nullable=False), sa.Column("title", sa.String(200), nullable=False), sa.Column("tagline", sa.String(500), nullable=False), sa.Column("problem", sa.Text()), sa.Column("solution", sa.Text()), sa.Column("how_it_works_md", sa.Text()), sa.Column("features", sa.JSON(), nullable=False), sa.Column("challenges", sa.Text()), sa.Column("results", sa.Text()), sa.Column("tech_stack", sa.JSON(), nullable=False), sa.Column("github_url", sa.String(500)), sa.Column("live_url", sa.String(500)), sa.Column("demo_video_url", sa.String(500)), sa.Column("cover_image", sa.String(500)), sa.Column("screenshots", sa.JSON(), nullable=False), sa.Column("status", sa.String(20), nullable=False), sa.Column("start_date", sa.Date()), sa.Column("end_date", sa.Date()), sa.Column("is_featured", sa.Boolean(), nullable=False), sa.Column("is_visible", sa.Boolean(), nullable=False), sa.Column("sort_order", sa.Integer(), nullable=False), *_timestamps())
    op.create_table("achievements", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(200), nullable=False), sa.Column("description", sa.Text()), sa.Column("category", sa.String(30), nullable=False), sa.Column("date", sa.Date()), sa.Column("link_url", sa.String(500)), sa.Column("image_path", sa.String(500)), sa.Column("icon_key", sa.String(40)), sa.Column("is_featured", sa.Boolean(), nullable=False), sa.Column("is_visible", sa.Boolean(), nullable=False), sa.Column("sort_order", sa.Integer(), nullable=False), *_timestamps())
    op.create_table("certifications", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("title", sa.String(200), nullable=False), sa.Column("issuer", sa.String(200)), sa.Column("issue_date", sa.Date()), sa.Column("credential_url", sa.String(500)), sa.Column("image_path", sa.String(500)), sa.Column("is_visible", sa.Boolean(), nullable=False), sa.Column("sort_order", sa.Integer(), nullable=False), *_timestamps())
    op.create_table("education", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("degree", sa.String(200), nullable=False), sa.Column("institute", sa.String(200), nullable=False), sa.Column("location", sa.String(200), nullable=False), sa.Column("board_or_university", sa.String(200), nullable=False), sa.Column("end_year", sa.Integer(), nullable=False), sa.Column("score_text", sa.String(200), nullable=False), sa.Column("sort_order", sa.Integer(), nullable=False), *_timestamps())
    op.create_table("activity_log", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("date", sa.Date(), nullable=False), sa.Column("category", sa.String(20), nullable=False), sa.Column("count", sa.Integer(), nullable=False), sa.Column("note", sa.String(500)), sa.Column("source", sa.String(20), nullable=False), sa.UniqueConstraint("date", "category", "source"), sa.CheckConstraint("count >= 1"), *_timestamps())
    op.create_table("messages", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(80), nullable=False), sa.Column("email", sa.String(320), nullable=False), sa.Column("message", sa.Text(), nullable=False), sa.Column("is_read", sa.Boolean(), nullable=False), sa.Column("ip_hash", sa.String(64), nullable=False), *_timestamps())


def downgrade() -> None:
    op.drop_table("messages")
    op.drop_table("activity_log")
    op.drop_table("education")
    op.drop_table("certifications")
    op.drop_table("achievements")
    op.drop_table("projects")
    op.drop_table("skills")
    op.drop_table("skill_categories")
    op.drop_table("profile")
    op.drop_table("admin_users")
