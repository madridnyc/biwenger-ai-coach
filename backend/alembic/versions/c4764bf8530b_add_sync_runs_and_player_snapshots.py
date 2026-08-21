"""add sync runs and player snapshots

Revision ID: c4764bf8530b
Revises: bc6418155f6f
Create Date: 2026-07-30 11:50:25.617420

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c4764bf8530b"
down_revision: Union[str, Sequence[str], None] = "bc6418155f6f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "sync_runs",
        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "provider",
            sa.String(length=50),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=30),
            nullable=False,
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "finished_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "duration_ms",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "error_message",
            sa.String(length=500),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    with op.batch_alter_table(
        "sync_runs",
        schema=None,
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_sync_runs_id"),
            ["id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_sync_runs_status"),
            ["status"],
            unique=False,
        )

    op.create_table(
        "player_snapshots",
        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "sync_run_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "player_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "captured_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "price",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "points",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "average_points",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "injured",
            sa.Boolean(),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=30),
            nullable=False,
        ),
        sa.Column(
            "team_id",
            sa.Integer(),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["players.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["sync_run_id"],
            ["sync_runs.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["team_id"],
            ["teams.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "sync_run_id",
            "player_id",
            name="uq_player_snapshots_sync_run_player",
        ),
    )

    with op.batch_alter_table(
        "player_snapshots",
        schema=None,
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_player_snapshots_captured_at"),
            ["captured_at"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_player_snapshots_id"),
            ["id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_player_snapshots_player_id"),
            ["player_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_player_snapshots_sync_run_id"),
            ["sync_run_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_player_snapshots_team_id"),
            ["team_id"],
            unique=False,
        )


def downgrade() -> None:
    """Downgrade schema."""

    with op.batch_alter_table(
        "player_snapshots",
        schema=None,
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("ix_player_snapshots_team_id")
        )
        batch_op.drop_index(
            batch_op.f("ix_player_snapshots_sync_run_id")
        )
        batch_op.drop_index(
            batch_op.f("ix_player_snapshots_player_id")
        )
        batch_op.drop_index(
            batch_op.f("ix_player_snapshots_id")
        )
        batch_op.drop_index(
            batch_op.f("ix_player_snapshots_captured_at")
        )

    op.drop_table("player_snapshots")

    with op.batch_alter_table(
        "sync_runs",
        schema=None,
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("ix_sync_runs_status")
        )
        batch_op.drop_index(
            batch_op.f("ix_sync_runs_id")
        )

    op.drop_table("sync_runs")