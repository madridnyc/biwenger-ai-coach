"""add preseason player metrics

Revision ID: cf5568620050
Revises: 2ce07ffef729
Create Date: 2026-07-31 18:50:38.321170

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "cf5568620050"
down_revision: Union[str, Sequence[str], None] = "2ce07ffef729"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add preseason metrics to players and player snapshots."""

    with op.batch_alter_table(
        "player_snapshots",
        schema=None,
    ) as batch_op:
        batch_op.add_column(
            sa.Column(
                "fantasy_price",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "price_increment",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "previous_season_points",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "matches_played",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "status_info",
                sa.Text(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "status_changed_at",
                sa.DateTime(timezone=True),
                nullable=True,
            )
        )

    with op.batch_alter_table(
        "players",
        schema=None,
    ) as batch_op:
        batch_op.add_column(
            sa.Column(
                "fantasy_price",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "price_increment",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "previous_season_points",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "matches_played",
                sa.Integer(),
                server_default=sa.text("0"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "status_info",
                sa.Text(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "status_changed_at",
                sa.DateTime(timezone=True),
                nullable=True,
            )
        )


def downgrade() -> None:
    """Remove preseason metrics from players and player snapshots."""

    with op.batch_alter_table(
        "players",
        schema=None,
    ) as batch_op:
        batch_op.drop_column("status_changed_at")
        batch_op.drop_column("status_info")
        batch_op.drop_column("matches_played")
        batch_op.drop_column("previous_season_points")
        batch_op.drop_column("price_increment")
        batch_op.drop_column("fantasy_price")

    with op.batch_alter_table(
        "player_snapshots",
        schema=None,
    ) as batch_op:
        batch_op.drop_column("status_changed_at")
        batch_op.drop_column("status_info")
        batch_op.drop_column("matches_played")
        batch_op.drop_column("previous_season_points")
        batch_op.drop_column("price_increment")
        batch_op.drop_column("fantasy_price")
