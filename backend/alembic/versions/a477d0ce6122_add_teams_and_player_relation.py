"""add teams and player relation

Revision ID: a477d0ce6122
Revises: 803b26430842
Create Date: 2026-07-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "a477d0ce6122"
down_revision: str | None = "803b26430842"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "teams",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("external_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("short_name", sa.String(length=20), nullable=True),
        sa.Column("country", sa.String(length=80), nullable=True),
        sa.Column("logo_url", sa.String(length=500), nullable=True),
        sa.Column("competition_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["competition_id"],
            ["competitions.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_id"),
    )

    op.create_index(
        "ix_teams_id",
        "teams",
        ["id"],
        unique=False,
    )
    op.create_index(
        "ix_teams_external_id",
        "teams",
        ["external_id"],
        unique=True,
    )
    op.create_index(
        "ix_teams_competition_id",
        "teams",
        ["competition_id"],
        unique=False,
    )

    # SQLite necesita batch mode para modificar una tabla existente.
    with op.batch_alter_table("players", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "team_id",
                sa.Integer(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("(CURRENT_TIMESTAMP)"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("(CURRENT_TIMESTAMP)"),
                nullable=False,
            )
        )

        batch_op.create_index(
            "ix_players_team_id",
            ["team_id"],
            unique=False,
        )

        batch_op.create_foreign_key(
            "fk_players_team_id_teams",
            "teams",
            ["team_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("players", schema=None) as batch_op:
        batch_op.drop_constraint(
            "fk_players_team_id_teams",
            type_="foreignkey",
        )
        batch_op.drop_index("ix_players_team_id")
        batch_op.drop_column("updated_at")
        batch_op.drop_column("created_at")
        batch_op.drop_column("team_id")

    op.drop_index(
        "ix_teams_competition_id",
        table_name="teams",
    )
    op.drop_index(
        "ix_teams_external_id",
        table_name="teams",
    )
    op.drop_index(
        "ix_teams_id",
        table_name="teams",
    )
    op.drop_table("teams")