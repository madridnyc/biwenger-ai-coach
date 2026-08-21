from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.league import League
    from app.models.lineup import Lineup
    from app.models.market_player import MarketPlayer
    from app.models.recommendation import Recommendation
    from app.models.rival_profile import RivalProfile
    from app.models.squad_player import SquadPlayer
    from app.models.transfer import Transfer
    from app.models.user import User


class LeagueMember(Base):
    __tablename__ = "league_members"

    __table_args__ = (
        UniqueConstraint(
            "league_id",
            "user_id",
            name="uq_league_members_league_user",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    external_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        index=True,
    )

    league_id: Mapped[int] = mapped_column(
        ForeignKey("leagues.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    team_name: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
    )

    balance: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    total_points: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    ranking_position: Mapped[int | None] = mapped_column(
        Integer,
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

    league: Mapped["League"] = relationship(
        back_populates="members",
    )

    user: Mapped["User"] = relationship(
        back_populates="league_memberships",
    )

    squad_players: Mapped[list["SquadPlayer"]] = relationship(
        back_populates="league_member",
        cascade="all, delete-orphan",
    )

    market_listings: Mapped[list["MarketPlayer"]] = relationship(
        back_populates="seller_member",
    )

    purchases: Mapped[list["Transfer"]] = relationship(
        foreign_keys="Transfer.buyer_member_id",
        back_populates="buyer_member",
    )

    sales: Mapped[list["Transfer"]] = relationship(
        foreign_keys="Transfer.seller_member_id",
        back_populates="seller_member",
    )

    lineups: Mapped[list["Lineup"]] = relationship(
        back_populates="league_member",
        cascade="all, delete-orphan",
    )

    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="league_member",
        cascade="all, delete-orphan",
    )

    rival_profile: Mapped["RivalProfile | None"] = relationship(
        back_populates="league_member",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def __repr__(self) -> str:
        return (
            f"<LeagueMember("
            f"id={self.id}, "
            f"league_id={self.league_id}, "
            f"user_id={self.user_id}, "
            f"balance={self.balance}"
            f")>"
        )
