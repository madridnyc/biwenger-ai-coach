from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.competition import Competition
    from app.models.fixture import Fixture
    from app.models.player import Player


class Team(Base):
    __tablename__ = "teams"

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

    short_name: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    country: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True,
    )

    logo_url: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    competition_id: Mapped[int] = mapped_column(
        ForeignKey("competitions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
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
        back_populates="teams",
    )

    players: Mapped[list["Player"]] = relationship(
        back_populates="team_relation",
        cascade="all, delete-orphan",
    )

    home_fixtures: Mapped[list["Fixture"]] = relationship(
        foreign_keys="Fixture.home_team_id",
        back_populates="home_team",
        cascade="all, delete-orphan",
    )

    away_fixtures: Mapped[list["Fixture"]] = relationship(
        foreign_keys="Fixture.away_team_id",
        back_populates="away_team",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Team(id={self.id}, "
            f"name='{self.name}', "
            f"competition_id={self.competition_id})>"
        )
