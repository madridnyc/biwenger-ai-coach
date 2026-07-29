from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.league import League
    from app.models.league_member import LeagueMember
    from app.models.player import Player


class Transfer(Base):
    __tablename__ = "transfers"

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

    league_id: Mapped[int] = mapped_column(
        ForeignKey("leagues.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    buyer_member_id: Mapped[int | None] = mapped_column(
        ForeignKey("league_members.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    seller_member_id: Mapped[int | None] = mapped_column(
        ForeignKey("league_members.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    price: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    transfer_type: Mapped[str] = mapped_column(
        String(30),
        default="purchase",
        nullable=False,
    )

    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    league: Mapped["League"] = relationship(
        back_populates="transfers",
    )

    player: Mapped["Player"] = relationship(
        back_populates="transfers",
    )

    buyer_member: Mapped["LeagueMember | None"] = relationship(
        foreign_keys=[buyer_member_id],
        back_populates="purchases",
    )

    seller_member: Mapped["LeagueMember | None"] = relationship(
        foreign_keys=[seller_member_id],
        back_populates="sales",
    )