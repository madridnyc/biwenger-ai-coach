from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.lineup import Lineup
    from app.models.player import Player


class LineupPlayer(Base):
    __tablename__ = "lineup_players"

    __table_args__ = (
        UniqueConstraint(
            "lineup_id",
            "player_id",
            name="uq_lineup_players_lineup_player",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    lineup_id: Mapped[int] = mapped_column(
        ForeignKey("lineups.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    position: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    position_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    is_captain: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    points: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    lineup: Mapped["Lineup"] = relationship(
        back_populates="players",
    )

    player: Mapped["Player"] = relationship(
        back_populates="lineup_entries",
    )