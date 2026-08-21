from datetime import datetime

from pydantic import BaseModel, Field


class CoachDailyPlayerSummary(BaseModel):
    player_id: int
    player_name: str

    decision: str

    score: int
    priority: int
    confidence: float

    risk_score: int
    potential_score: int


class CoachDailySummaryResponse(BaseModel):
    league_member_id: int
    generated_at: datetime

    formation: str | None
    complete_lineup: bool

    captain: str | None
    goalscorer: str | None

    expected_points: int
    lineup_score: int
    lineup_average_score: float

    confidence: float
    strategic_confidence: float

    requires_attention: bool

    headline: str
    summary: str

    players_to_protect: list[
        CoachDailyPlayerSummary
    ] = Field(
        default_factory=list,
    )

    players_to_keep: list[
        CoachDailyPlayerSummary
    ] = Field(
        default_factory=list,
    )

    players_to_monitor: list[
        CoachDailyPlayerSummary
    ] = Field(
        default_factory=list,
    )

    players_to_sell: list[
        CoachDailyPlayerSummary
    ] = Field(
        default_factory=list,
    )

    urgent_sales: list[
        CoachDailyPlayerSummary
    ] = Field(
        default_factory=list,
    )

    high_risk_players: list[
        CoachDailyPlayerSummary
    ] = Field(
        default_factory=list,
    )

    recommended_transfers: list[str] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )

    top_actions: list[str] = Field(
        default_factory=list,
    )