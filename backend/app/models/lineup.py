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
    from app.models.league_member import LeagueMember
    from app.models.lineup_player import LineupPlayer


class Lineup(Base):
    __tablename__ = "lineups"

    __table_args__ = (
        UniqueConstraint(
            "league_member_id",
            "matchday",
            name="uq_lineups_member_matchday",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    league_member_id: Mapped[int] = mapped_column(
        ForeignKey("league_members.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    matchday: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        index=True,
    )

    formation: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    total_points: Mapped[int | None] = mapped_column(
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

    league_member: Mapped["LeagueMember"] = relationship(
        back_populates="lineups",
    )

    players: Mapped[list["LineupPlayer"]] = relationship(
        back_populates="lineup",
        cascade="all, delete-orphan",
    )