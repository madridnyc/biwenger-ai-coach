from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


FixtureContextLevel = Literal[
    "very_favorable",
    "favorable",
    "balanced",
    "difficult",
    "very_difficult",
    "unknown",
]


class FixtureContextMetric(BaseModel):
    name: str

    team_value: int
    opponent_value: int

    difference: int


class PlayerFixtureContextResponse(BaseModel):
    player_id: int
    player_name: str
    position: str

    team_id: int
    team_name: str

    fixture_id: int
    external_fixture_id: int

    opponent_id: int
    opponent_name: str

    is_home: bool

    starts_at: datetime | None
    status: str

    external_round_id: int | None
    matchday: int | None

    team_rating: int
    opponent_rating: int
    rating_difference: int

    context_score: int
    context_level: FixtureContextLevel
    confidence: float

    metrics: list[FixtureContextMetric] = Field(
        default_factory=list,
    )

    reasons: list[str] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )