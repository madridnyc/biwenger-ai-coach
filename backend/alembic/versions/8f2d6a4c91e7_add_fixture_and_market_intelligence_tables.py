"""add fixture and market intelligence tables

Revision ID: 8f2d6a4c91e7
Revises: 516c04dd101d
Create Date: 2026-08-21
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "8f2d6a4c91e7"
down_revision: str | None = "516c04dd101d"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    _replace_league_competition_foreign_key(
        ondelete="CASCADE",
    )

    op.create_table(
        "fixtures",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("external_id", sa.Integer(), nullable=False),
        sa.Column("competition_id", sa.Integer(), nullable=False),
        sa.Column(
            "external_competition_id",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column("external_round_id", sa.Integer(), nullable=True),
        sa.Column("matchday", sa.Integer(), nullable=True),
        sa.Column("home_team_id", sa.Integer(), nullable=False),
        sa.Column("away_team_id", sa.Integer(), nullable=False),
        sa.Column(
            "starts_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("home_score", sa.Integer(), nullable=True),
        sa.Column("away_score", sa.Integer(), nullable=True),
        sa.Column("home_difficulty_rating", sa.Integer(), nullable=False),
        sa.Column("away_difficulty_rating", sa.Integer(), nullable=False),
        sa.Column("home_form_value", sa.Integer(), nullable=False),
        sa.Column("home_form_weight", sa.Integer(), nullable=False),
        sa.Column("away_form_value", sa.Integer(), nullable=False),
        sa.Column("away_form_weight", sa.Integer(), nullable=False),
        sa.Column(
            "home_goal_difference_value",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "home_goal_difference_weight",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "away_goal_difference_value",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "away_goal_difference_weight",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column("home_away_value", sa.Integer(), nullable=False),
        sa.Column("home_away_weight", sa.Integer(), nullable=False),
        sa.Column("away_home_away_value", sa.Integer(), nullable=False),
        sa.Column("away_home_away_weight", sa.Integer(), nullable=False),
        sa.Column("home_standings_value", sa.Integer(), nullable=False),
        sa.Column("home_standings_weight", sa.Integer(), nullable=False),
        sa.Column("away_standings_value", sa.Integer(), nullable=False),
        sa.Column("away_standings_weight", sa.Integer(), nullable=False),
        sa.Column("preview", sa.Text(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["away_team_id"],
            ["teams.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["competition_id"],
            ["competitions.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["home_team_id"],
            ["teams.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "external_id",
            name="uq_fixtures_external_id",
        ),
    )

    _create_indexes(
        "fixtures",
        (
            "id",
            "external_id",
            "competition_id",
            "external_competition_id",
            "external_round_id",
            "matchday",
            "home_team_id",
            "away_team_id",
            "starts_at",
            "status",
        ),
        unique_columns={"external_id"},
    )

    op.create_table(
        "league_board_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("league_id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=30), nullable=False),
        sa.Column("operation_type", sa.String(length=30), nullable=True),
        sa.Column("player_id", sa.Integer(), nullable=True),
        sa.Column("from_member_id", sa.Integer(), nullable=True),
        sa.Column("to_member_id", sa.Integer(), nullable=True),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.Column("raw_payload", sa.JSON(), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["from_member_id"],
            ["league_members.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["league_id"],
            ["leagues.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["players.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["to_member_id"],
            ["league_members.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    _create_indexes(
        "league_board_events",
        (
            "id",
            "fingerprint",
            "league_id",
            "event_type",
            "operation_type",
            "player_id",
            "from_member_id",
            "to_member_id",
            "occurred_at",
        ),
        unique_columns={"fingerprint"},
    )

    op.create_table(
        "market_bids",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("board_event_id", sa.Integer(), nullable=False),
        sa.Column("league_id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=True),
        sa.Column("bidder_member_id", sa.Integer(), nullable=True),
        sa.Column("amount", sa.Integer(), nullable=False),
        sa.Column("is_winning", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["bidder_member_id"],
            ["league_members.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["board_event_id"],
            ["league_board_events.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["league_id"],
            ["leagues.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["players.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "board_event_id",
            "bidder_member_id",
            "amount",
            "is_winning",
            name="uq_market_bids_event_bidder_amount_winner",
        ),
    )

    _create_indexes(
        "market_bids",
        (
            "id",
            "board_event_id",
            "league_id",
            "player_id",
            "bidder_member_id",
            "is_winning",
        ),
    )


def downgrade() -> None:
    op.drop_table("market_bids")
    op.drop_table("league_board_events")
    op.drop_table("fixtures")
    _replace_league_competition_foreign_key(
        ondelete=None,
    )


def _replace_league_competition_foreign_key(
    *,
    ondelete: str | None,
) -> None:
    foreign_key = next(
        constraint
        for constraint in sa.inspect(
            op.get_bind(),
        ).get_foreign_keys("leagues")
        if constraint.get("constrained_columns")
        == ["competition_id"]
    )
    constraint_name = foreign_key.get("name") or (
        "fk_leagues_competition_id_competitions"
    )
    naming_convention = {
        "fk": (
            "fk_%(table_name)s_%(column_0_name)s_"
            "%(referred_table_name)s"
        ),
    }

    with op.batch_alter_table(
        "leagues",
        schema=None,
        naming_convention=naming_convention,
    ) as batch_op:
        batch_op.drop_constraint(
            constraint_name,
            type_="foreignkey",
        )
        batch_op.create_foreign_key(
            "fk_leagues_competition_id_competitions",
            "competitions",
            ["competition_id"],
            ["id"],
            ondelete=ondelete,
        )


def _create_indexes(
    table_name: str,
    columns: tuple[str, ...],
    *,
    unique_columns: set[str] | None = None,
) -> None:
    unique_columns = unique_columns or set()

    for column_name in columns:
        op.create_index(
            op.f(f"ix_{table_name}_{column_name}"),
            table_name,
            [column_name],
            unique=column_name in unique_columns,
        )
