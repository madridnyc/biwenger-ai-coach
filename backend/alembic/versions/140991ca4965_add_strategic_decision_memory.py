"""add strategic decision memory

Revision ID: 140991ca4965
Revises: 6e73cf8e3d45
Create Date: 2026-07-31 11:33:50.417262

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "140991ca4965"
down_revision: Union[str, Sequence[str], None] = "6e73cf8e3d45"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the strategic decision memory table."""

    op.create_table(
        "decision_memories",
        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "league_member_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "recommendation_id",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "player_id",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "decision_type",
            sa.String(length=50),
            nullable=False,
        ),
        sa.Column(
            "action",
            sa.String(length=50),
            nullable=False,
        ),
        sa.Column(
            "source",
            sa.String(length=50),
            nullable=False,
        ),
        sa.Column(
            "user_response",
            sa.String(length=30),
            nullable=False,
        ),
        sa.Column(
            "outcome",
            sa.String(length=30),
            nullable=False,
        ),
        sa.Column(
            "confidence",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "expected_impact",
            sa.Float(),
            nullable=True,
        ),
        sa.Column(
            "actual_impact",
            sa.Float(),
            nullable=True,
        ),
        sa.Column(
            "title",
            sa.String(length=200),
            nullable=False,
        ),
        sa.Column(
            "reason",
            sa.Text(),
            nullable=False,
        ),
        sa.Column(
            "context_data",
            sa.Text(),
            nullable=True,
        ),
        sa.Column(
            "recommended_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "responded_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "evaluated_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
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
            ["league_member_id"],
            ["league_members.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["players.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["recommendation_id"],
            ["recommendations.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    with op.batch_alter_table(
        "decision_memories",
        schema=None,
    ) as batch_op:
        batch_op.create_index(
            batch_op.f(
                "ix_decision_memories_decision_type"
            ),
            ["decision_type"],
            unique=False,
        )

        batch_op.create_index(
            batch_op.f(
                "ix_decision_memories_id"
            ),
            ["id"],
            unique=False,
        )

        batch_op.create_index(
            batch_op.f(
                "ix_decision_memories_league_member_id"
            ),
            ["league_member_id"],
            unique=False,
        )

        batch_op.create_index(
            batch_op.f(
                "ix_decision_memories_outcome"
            ),
            ["outcome"],
            unique=False,
        )

        batch_op.create_index(
            batch_op.f(
                "ix_decision_memories_player_id"
            ),
            ["player_id"],
            unique=False,
        )

        batch_op.create_index(
            batch_op.f(
                "ix_decision_memories_recommendation_id"
            ),
            ["recommendation_id"],
            unique=False,
        )

        batch_op.create_index(
            batch_op.f(
                "ix_decision_memories_user_response"
            ),
            ["user_response"],
            unique=False,
        )


def downgrade() -> None:
    """Remove the strategic decision memory table."""

    with op.batch_alter_table(
        "decision_memories",
        schema=None,
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f(
                "ix_decision_memories_user_response"
            )
        )

        batch_op.drop_index(
            batch_op.f(
                "ix_decision_memories_recommendation_id"
            )
        )

        batch_op.drop_index(
            batch_op.f(
                "ix_decision_memories_player_id"
            )
        )

        batch_op.drop_index(
            batch_op.f(
                "ix_decision_memories_outcome"
            )
        )

        batch_op.drop_index(
            batch_op.f(
                "ix_decision_memories_league_member_id"
            )
        )

        batch_op.drop_index(
            batch_op.f(
                "ix_decision_memories_id"
            )
        )

        batch_op.drop_index(
            batch_op.f(
                "ix_decision_memories_decision_type"
            )
        )

    op.drop_table("decision_memories")
