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
    from app.models.league import League
    from app.models.league_board_event import LeagueBoardEvent
    from app.models.league_member import LeagueMember
    from app.models.player import Player


class MarketBid(Base):
    """
    Puja detectada dentro de un evento del tablón de Biwenger.

    Incluye tanto la puja ganadora como las pujas competidoras.
    """

    __tablename__ = "market_bids"

    __table_args__ = (
        UniqueConstraint(
            "board_event_id",
            "bidder_member_id",
            "amount",
            "is_winning",
            name=(
                "uq_market_bids_event_bidder_amount_winner"
            ),
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    board_event_id: Mapped[int] = mapped_column(
        ForeignKey(
            "league_board_events.id",
            ondelete="CASCADE",
        ),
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

    player_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "players.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    bidder_member_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "league_members.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    amount: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    is_winning: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    board_event: Mapped["LeagueBoardEvent"] = relationship(
        back_populates="bids",
    )

    league: Mapped["League"] = relationship(
        back_populates="market_bids",
    )

    player: Mapped["Player | None"] = relationship()

    bidder_member: Mapped["LeagueMember | None"] = relationship()

    def __repr__(self) -> str:
        return (
            f"<MarketBid("
            f"id={self.id}, "
            f"board_event_id={self.board_event_id}, "
            f"bidder_member_id={self.bidder_member_id}, "
            f"amount={self.amount}, "
            f"is_winning={self.is_winning}"
            f")>"
        )