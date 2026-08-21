from typing import Literal

from pydantic import BaseModel, Field


PlayerStatusLevel = Literal[
    "positive",
    "warning",
    "danger",
    "neutral",
    "info",
]


class PlayerStatusBadge(BaseModel):
    code: str
    label: str
    level: PlayerStatusLevel
    tooltip: str | None = None


class LineupSelectionPlayer(BaseModel):
    squad_player_id: int
    player_id: int

    player_name: str

    photo_url: str | None = None

    position: str

    team_name: str | None = None
    team_logo_url: str | None = None

    score: int
    grade: str

    fixture_adjustment: int = 0

    fixture_context_score: int | None = None
    fixture_context_level: str | None = None

    opponent_name: str | None = None
    is_home: bool | None = None

    fixture_reason: str | None = None
    fixture_confidence: float | None = None

    current_value: int

    price_increment: int = 0

    injured: bool

    status: str = "ok"
    status_info: str | None = None

    starting_probability: float = 0.0
    expected_minutes: int = 0

    availability_status: str = "unknown"

    is_captain: bool

    status_badges: list[
        PlayerStatusBadge
    ] = Field(
        default_factory=list,
    )


class LineupSelectionResponse(BaseModel):
    league_member_id: int

    position: str

    requested_count: int
    selected_count: int

    exclude_injured: bool

    selected_players: list[
        LineupSelectionPlayer
    ] = Field(
        default_factory=list,
    )