"""add user token_version for session revocation

Revision ID: 9a4f2c7e1b08
Revises: 6e61fca4ffbc
Create Date: 2026-12-05 01:30:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "9a4f2c7e1b08"
down_revision: str | None = "6e61fca4ffbc"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("token_version", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("users", "token_version")
