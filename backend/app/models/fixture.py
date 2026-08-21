from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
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
    from app.models.competition import Competition
    from app.models.team import Team


class Fixture(Base):
    __tablename__ = "fixtures"

    __table_args__ = (
        UniqueConstraint(
            "external_id",
            name="uq_fixtures_external_id",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    external_id: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        unique=True,
        index=True,
    )

    competition_id: Mapped[int] = mapped_column(
        ForeignKey(
            "competitions.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    external_competition_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        index=True,
    )

    external_round_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        index=True,
    )

    matchday: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        index=True,
    )

    home_team_id: Mapped[int] = mapped_column(
        ForeignKey(
            "teams.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    away_team_id: Mapped[int] = mapped_column(
        ForeignKey(
            "teams.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    starts_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="pending",
        index=True,
    )

    home_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    away_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    home_difficulty_rating: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=50,
    )

    away_difficulty_rating: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=50,
    )

    home_form_value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    home_form_weight: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    away_form_value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    away_form_weight: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    home_goal_difference_value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    home_goal_difference_weight: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    away_goal_difference_value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    away_goal_difference_weight: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    home_away_value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    home_away_weight: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    away_home_away_value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    away_home_away_weight: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    home_standings_value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    home_standings_weight: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    away_standings_value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    away_standings_weight: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    preview: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    summary: Mapped[str | None] = mapped_column(
        Text,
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

    competition: Mapped["Competition"] = relationship(
        back_populates="fixtures",
    )

    home_team: Mapped["Team"] = relationship(
        foreign_keys=[home_team_id],
        back_populates="home_fixtures",
    )

    away_team: Mapped["Team"] = relationship(
        foreign_keys=[away_team_id],
        back_populates="away_fixtures",
    )

    def __repr__(self) -> str:
        return (
            f"<Fixture("
            f"id={self.id}, "
            f"external_id={self.external_id}, "
            f"home_team_id={self.home_team_id}, "
            f"away_team_id={self.away_team_id}, "
            f"status='{self.status}'"
            f")>"
        )