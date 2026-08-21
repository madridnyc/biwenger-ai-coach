from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.player import Player
    from app.models.sync_run import SyncRun


class PlayerSnapshot(Base):
    __tablename__ = "player_snapshots"

    __table_args__ = (
        UniqueConstraint(
            "sync_run_id",
            "player_id",
            name="uq_player_snapshots_sync_run_player",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    sync_run_id: Mapped[int] = mapped_column(
        ForeignKey(
            "sync_runs.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    player_id: Mapped[int] = mapped_column(
        ForeignKey(
            "players.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    team_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "teams.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    price: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    fantasy_price: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    price_increment: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    points: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    previous_season_points: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    average_points: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    matches_played: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    injured: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    status_info: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    sync_run: Mapped["SyncRun"] = relationship(
        back_populates="player_snapshots",
    )

    player: Mapped["Player"] = relationship(
        back_populates="snapshots",
    )

    def __repr__(self) -> str:
        return (
            f"<PlayerSnapshot("
            f"id={self.id}, "
            f"player_id={self.player_id}, "
            f"price={self.price}, "
            f"points={self.points}, "
            f"matches_played={self.matches_played}"
            f")>"
        )