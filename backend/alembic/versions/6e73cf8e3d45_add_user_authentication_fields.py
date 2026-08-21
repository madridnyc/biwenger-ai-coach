"""add user authentication fields

Revision ID: 6e73cf8e3d45
Revises: c4764bf8530b
Create Date: 2026-07-31 00:21:33.373885

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "6e73cf8e3d45"
down_revision: Union[str, Sequence[str], None] = "c4764bf8530b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


TEMPORARY_PASSWORD_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$"
    "dGVtcG9yYXJ5X21pZ3JhdGlvbl9zYWx0"
    "$5Xx1PZVJz11JXkqWf4eBccxUuD7KXzfwf5XssNnHPOo"
)


def upgrade() -> None:
    """Upgrade schema."""

    with op.batch_alter_table(
        "users",
        schema=None,
    ) as batch_op:
        batch_op.add_column(
            sa.Column(
                "hashed_password",
                sa.String(length=255),
                nullable=True,
            )
        )

        batch_op.add_column(
            sa.Column(
                "is_superuser",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )

    op.execute(
        sa.text(
            """
            UPDATE users
            SET hashed_password = :password_hash
            WHERE hashed_password IS NULL
            """
        ).bindparams(
            password_hash=TEMPORARY_PASSWORD_HASH
        )
    )

    op.execute(
        sa.text(
            """
            UPDATE users
            SET email = 'legacy_user_' || id || '@invalid.local'
            WHERE email IS NULL
            """
        )
    )

    with op.batch_alter_table(
        "users",
        schema=None,
    ) as batch_op:
        batch_op.alter_column(
            "hashed_password",
            existing_type=sa.String(length=255),
            nullable=False,
        )

        batch_op.alter_column(
            "email",
            existing_type=sa.String(length=255),
            nullable=False,
        )

        batch_op.create_index(
            batch_op.f("ix_users_username"),
            ["username"],
            unique=True,
        )

        batch_op.alter_column(
            "is_superuser",
            existing_type=sa.Boolean(),
            server_default=None,
        )


def downgrade() -> None:
    """Downgrade schema."""

    with op.batch_alter_table(
        "users",
        schema=None,
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("ix_users_username")
        )

        batch_op.alter_column(
            "email",
            existing_type=sa.String(length=255),
            nullable=True,
        )

        batch_op.drop_column(
            "is_superuser"
        )

        batch_op.drop_column(
            "hashed_password"
        )
