"""add external connections

Revision ID: aa71e6fb93d2
Revises: 8f2d6a4c91e7
Create Date: 2026-08-22 00:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "aa71e6fb93d2"
down_revision: Union[str, Sequence[str], None] = "8f2d6a4c91e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "external_connections",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("external_account_id", sa.String(length=255), nullable=True),
        sa.Column("encrypted_credentials", sa.Text(), nullable=True),
        sa.Column("config_data", sa.JSON(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("last_validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "provider",
            name="uq_external_connections_user_provider",
        ),
    )
    op.create_index(
        op.f("ix_external_connections_id"),
        "external_connections",
        ["id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_external_connections_provider"),
        "external_connections",
        ["provider"],
        unique=False,
    )
    op.create_index(
        op.f("ix_external_connections_user_id"),
        "external_connections",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_external_connections_user_id"),
        table_name="external_connections",
    )
    op.drop_index(
        op.f("ix_external_connections_provider"),
        table_name="external_connections",
    )
    op.drop_index(
        op.f("ix_external_connections_id"),
        table_name="external_connections",
    )
    op.drop_table("external_connections")
