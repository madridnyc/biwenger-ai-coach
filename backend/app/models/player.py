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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.lineup_player import LineupPlayer
    from app.models.market_player import MarketPlayer
    from app.models.recommendation import Recommendation
    from app.models.player_snapshot import PlayerSnapshot
    from app.models.squad_player import SquadPlayer
    from app.models.team import Team
    from app.models.transfer import Transfer


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    biwenger_id: Mapped[int | None] = mapped_column(
        Integer,
        unique=True,
        nullable=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    # Campo temporal para mantener compatibilidad con el CRUD actual.
    # Más adelante podremos eliminarlo y utilizar solamente team_id.
    team: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
    )

    team_id: Mapped[int | None] = mapped_column(
        ForeignKey("teams.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    position: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    price: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    points: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    average_points: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
    )

    injured: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="ok",
        nullable=False,
    )

    photo_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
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

    previous_season_points: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    matches_played: Mapped[int] = mapped_column(
        Integer,
        default=0,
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

    team_relation: Mapped["Team | None"] = relationship(
        back_populates="players",
    )

    squad_entries: Mapped[list["SquadPlayer"]] = relationship(
        back_populates="player",
        cascade="all, delete-orphan",
    )

    market_entries: Mapped[list["MarketPlayer"]] = relationship(
        back_populates="player",
        cascade="all, delete-orphan",
    )

    transfers: Mapped[list["Transfer"]] = relationship(
        back_populates="player",
        cascade="all, delete-orphan",
    )

    lineup_entries: Mapped[list["LineupPlayer"]] = relationship(
        back_populates="player",
        cascade="all, delete-orphan",
    )

    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="player",
    )

    snapshots: Mapped[list["PlayerSnapshot"]] = relationship(
        back_populates="player",
        cascade="all, delete-orphan",
        order_by="PlayerSnapshot.captured_at",
    )

    def __repr__(self) -> str:
        return (
            f"<Player("
            f"id={self.id}, "
            f"name='{self.name}', "
            f"position='{self.position}', "
            f"team_id={self.team_id}"
            f")>"
        )
