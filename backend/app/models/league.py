from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.competition import Competition
    from app.models.league_board_event import LeagueBoardEvent
    from app.models.league_member import LeagueMember
    from app.models.market_player import MarketPlayer
    from app.models.market_bid import MarketBid
    from app.models.recommendation import Recommendation
    from app.models.transfer import Transfer


class League(Base):
    __tablename__ = "leagues"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    external_id: Mapped[int | None] = mapped_column(
        Integer,
        unique=True,
        nullable=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    competition_id: Mapped[int] = mapped_column(
        ForeignKey("competitions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    current_matchday: Mapped[int | None] = mapped_column(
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

    competition: Mapped["Competition"] = relationship(
        back_populates="leagues",
    )

    members: Mapped[list["LeagueMember"]] = relationship(
        back_populates="league",
        cascade="all, delete-orphan",
    )

    market_players: Mapped[list["MarketPlayer"]] = relationship(
        back_populates="league",
        cascade="all, delete-orphan",
    )

    transfers: Mapped[list["Transfer"]] = relationship(
        back_populates="league",
        cascade="all, delete-orphan",
    )

    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="league",
        cascade="all, delete-orphan",
    )

    board_events: Mapped[list["LeagueBoardEvent"]] = relationship(
        back_populates="league",
        cascade="all, delete-orphan",
    )

    market_bids: Mapped[list["MarketBid"]] = relationship(
        back_populates="league",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<League("
            f"id={self.id}, "
            f"name='{self.name}', "
            f"competition_id={self.competition_id}"
            f")>"
        )
