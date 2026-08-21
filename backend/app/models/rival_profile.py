from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.league_member import LeagueMember


class RivalProfile(Base):
    __tablename__ = "rival_profiles"

    __table_args__ = (
        UniqueConstraint(
            "league_member_id",
            name="uq_rival_profiles_league_member",
        ),
    )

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
        unique=True,
        index=True,
    )

    transfers_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    purchases_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    sales_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    total_purchase_spending: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    total_sales_income: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    average_purchase_price: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    average_sale_price: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    aggressiveness: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    activity_level: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    spending_index: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    liquidity_index: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    risk_index: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    speculation_index: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    preferred_position: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    profile_type: Mapped[str] = mapped_column(
        String(40),
        default="unknown",
        nullable=False,
        index=True,
    )

    confidence: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    analyzed_transfers_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    first_transfer_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    last_transfer_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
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

    league_member: Mapped["LeagueMember"] = relationship(
        back_populates="rival_profile",
    )

    def __repr__(self) -> str:
        return (
            f"<RivalProfile("
            f"id={self.id}, "
            f"league_member_id={self.league_member_id}, "
            f"profile_type='{self.profile_type}', "
            f"aggressiveness={self.aggressiveness}, "
            f"confidence={self.confidence}"
            f")>"
        )