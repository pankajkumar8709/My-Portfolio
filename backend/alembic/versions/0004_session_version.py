"""Add admin_users.session_version so logout and password changes can end existing sessions.

Revision ID: 0004_session_version
Revises: 0003_experience
"""
import sqlalchemy as sa

from alembic import op

revision = "0004_session_version"
down_revision = "0003_experience"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("admin_users") as batch:
        batch.add_column(sa.Column("session_version", sa.Integer(), nullable=False, server_default="0"))


def downgrade() -> None:
    with op.batch_alter_table("admin_users") as batch:
        batch.drop_column("session_version")
