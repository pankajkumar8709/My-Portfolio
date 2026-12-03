"""Add the experience table and the profile switch that shows or hides the section.

Revision ID: 0003_experience
Revises: 0002_integration_state
"""
import sqlalchemy as sa

from alembic import op

revision = "0003_experience"
down_revision = "0002_integration_state"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "experience",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("role", sa.String(200), nullable=False),
        sa.Column("company", sa.String(200), nullable=False),
        sa.Column("company_url", sa.String(500)),
        sa.Column("employment_type", sa.String(30), nullable=False, server_default="internship"),
        sa.Column("location", sa.String(200)),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date()),
        sa.Column("is_current", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("summary", sa.Text()),
        sa.Column("highlights", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("tech_stack", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("logo_path", sa.String(500)),
        sa.Column("is_visible", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.current_timestamp()),
    )
    with op.batch_alter_table("profile") as batch:
        batch.add_column(sa.Column("show_experience", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    with op.batch_alter_table("profile") as batch:
        batch.drop_column("show_experience")
    op.drop_table("experience")