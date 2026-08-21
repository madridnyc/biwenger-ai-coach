"""add rival profiles

Revision ID: 2ce07ffef729
Revises: 140991ca4965
Create Date: 2026-07-31 12:46:18.131672

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "2ce07ffef729"
down_revision: Union[str, Sequence[str], None] = "140991ca4965"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the rival profiles table."""

    op.create_table(
        "rival_profiles",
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
            "transfers_count",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "purchases_count",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "sales_count",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "total_purchase_spending",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "total_sales_income",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "average_purchase_price",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "average_sale_price",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "aggressiveness",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "activity_level",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "spending_index",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "liquidity_index",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "risk_index",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "speculation_index",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "preferred_position",
            sa.String(length=30),
            nullable=True,
        ),
        sa.Column(
            "profile_type",
            sa.String(length=40),
            nullable=False,
        ),
        sa.Column(
            "confidence",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "analyzed_transfers_count",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "first_transfer_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "last_transfer_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "calculated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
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
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "league_member_id",
            name="uq_rival_profiles_league_member",
        ),
    )

    with op.batch_alter_table(
        "rival_profiles",
        schema=None,
    ) as batch_op:
        batch_op.create_index(
            batch_op.f(
                "ix_rival_profiles_id"
            ),
            ["id"],
            unique=False,
        )

        batch_op.create_index(
            batch_op.f(
                "ix_rival_profiles_league_member_id"
            ),
            ["league_member_id"],
            unique=True,
        )

        batch_op.create_index(
            batch_op.f(
                "ix_rival_profiles_profile_type"
            ),
            ["profile_type"],
            unique=False,
        )


def downgrade() -> None:
    """Remove the rival profiles table."""

    with op.batch_alter_table(
        "rival_profiles",
        schema=None,
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f(
                "ix_rival_profiles_profile_type"
            )
        )

        batch_op.drop_index(
            batch_op.f(
                "ix_rival_profiles_league_member_id"
            )
        )

        batch_op.drop_index(
            batch_op.f(
                "ix_rival_profiles_id"
            )
        )

    op.drop_table("rival_profiles")
