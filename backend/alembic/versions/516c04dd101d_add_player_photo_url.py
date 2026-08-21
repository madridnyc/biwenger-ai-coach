"""add player photo url

Revision ID: 516c04dd101d
Revises: cf5568620050
Create Date: 2026-08-02
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "516c04dd101d"
down_revision: str | None = "cf5568620050"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "players",
        sa.Column(
            "photo_url",
            sa.String(length=500),
            nullable=True,
        ),
    )


def downgrade() -> None:
    with op.batch_alter_table(
        "players",
        schema=None,
    ) as batch_op:
        batch_op.drop_column(
            "photo_url"
        )
