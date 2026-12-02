"""Add OAuth 2.0 provider columns and nullable password_hash on users.

Revision ID: 0002_oauth_fields
Revises: 0001_initial_schema
Create Date: 2026-11-29
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0002_oauth_fields"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("password_hash", existing_type=sa.String(255), nullable=True)
        batch_op.add_column(sa.Column("oauth_provider", sa.String(32), nullable=True))
        batch_op.add_column(sa.Column("oauth_sub", sa.String(128), nullable=True))
        batch_op.add_column(sa.Column("avatar_url", sa.String(512), nullable=True))
        batch_op.create_index("ix_users_oauth_sub", ["oauth_sub"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_oauth_sub")
        batch_op.drop_column("avatar_url")
        batch_op.drop_column("oauth_sub")
        batch_op.drop_column("oauth_provider")
        batch_op.alter_column("password_hash", existing_type=sa.String(255), nullable=False)
