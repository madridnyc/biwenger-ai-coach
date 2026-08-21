from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database.database import Base

if TYPE_CHECKING:
    from app.models.fixture import Fixture
    from app.models.league import League
    from app.models.team import Team


class Competition(Base):
    __tablename__ = "competitions"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    country: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )

    season: Mapped[str] = mapped_column(
        String(20),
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

    leagues: Mapped[list["League"]] = relationship(
        back_populates="competition",
        cascade="all, delete-orphan",
    )

    teams: Mapped[list["Team"]] = relationship(
        back_populates="competition",
        cascade="all, delete-orphan",
    )

    fixtures: Mapped[list["Fixture"]] = relationship(
        back_populates="competition",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Competition(id={self.id}, "
            f"name='{self.name}', "
            f"country='{self.country}', "
            f"season='{self.season}')>"
        )
