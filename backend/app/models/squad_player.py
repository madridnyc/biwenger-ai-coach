from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.league_member import LeagueMember
    from app.models.player import Player


class SquadPlayer(Base):
    __tablename__ = "squad_players"

    __table_args__ = (
        UniqueConstraint(
            "league_member_id",
            "player_id",
            name="uq_squad_players_member_player",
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

    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    purchase_price: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    purchase_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    current_value: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    sell_price: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    is_captain: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    is_transferable: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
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
        back_populates="squad_players",
    )

    player: Mapped["Player"] = relationship(
        back_populates="squad_entries",
    )