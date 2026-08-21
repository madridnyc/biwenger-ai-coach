from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database.database import Base


class DecisionMemory(Base):
    __tablename__ = "decision_memories"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    league_member_id: Mapped[int] = mapped_column(
        ForeignKey(
            "league_members.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    recommendation_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "recommendations.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    player_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "players.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    decision_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    source: Mapped[str] = mapped_column(
        String(50),
        default="automatic_coach",
        nullable=False,
    )

    user_response: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
        index=True,
    )

    outcome: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False,
        index=True,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    expected_impact: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    actual_impact: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    context_data: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    recommended_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    evaluated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<DecisionMemory("
            f"id={self.id}, "
            f"league_member_id={self.league_member_id}, "
            f"decision_type='{self.decision_type}', "
            f"action='{self.action}', "
            f"user_response='{self.user_response}', "
            f"outcome='{self.outcome}'"
            f")>"
        )