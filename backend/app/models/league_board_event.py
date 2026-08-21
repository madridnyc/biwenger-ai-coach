from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.league import League
    from app.models.league_member import LeagueMember
    from app.models.market_bid import MarketBid
    from app.models.player import Player


class LeagueBoardEvent(Base):
    """
    Operación individual extraída del tablón de actividad de Biwenger.

    Cada elemento de ``data.league.board[*].content`` se guarda como
    un evento independiente. De esta forma, un bloque que incluya
    cinco fichajes genera cinco registros distintos.
    """

    __tablename__ = "league_board_events"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    fingerprint: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
        index=True,
    )

    league_id: Mapped[int] = mapped_column(
        ForeignKey(
            "leagues.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    event_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    operation_type: Mapped[str | None] = mapped_column(
        String(30),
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

    from_member_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "league_members.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    to_member_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "league_members.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    amount: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    raw_payload: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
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

    league: Mapped["League"] = relationship(
        back_populates="board_events",
    )

    player: Mapped["Player | None"] = relationship()

    from_member: Mapped["LeagueMember | None"] = relationship(
        foreign_keys=[from_member_id],
    )

    to_member: Mapped["LeagueMember | None"] = relationship(
        foreign_keys=[to_member_id],
    )

    bids: Mapped[list["MarketBid"]] = relationship(
        back_populates="board_event",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<LeagueBoardEvent("
            f"id={self.id}, "
            f"league_id={self.league_id}, "
            f"event_type='{self.event_type}', "
            f"operation_type='{self.operation_type}', "
            f"player_id={self.player_id}, "
            f"amount={self.amount}"
            f")>"
        )