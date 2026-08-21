from pydantic import BaseModel, Field


class SquadStrategyPlayer(BaseModel):
    player_id: int
    player_name: str

    decision: str
    priority: int

    score: int
    grade: str
    confidence: float

    risk_score: int
    potential_score: int
    opportunity_score: int

    expected_profit: int
    expected_roi_percentage: float

    summary: str
    warnings: list[str] = Field(
        default_factory=list,
    )


class SquadStrategySummaryResponse(BaseModel):
    players_count: int

    protect_count: int
    keep_count: int
    monitor_count: int
    sell_count: int
    sell_now_count: int
    avoid_count: int

    average_score: float
    average_confidence: float
    average_risk: float
    average_potential: float

    headline: str
    overview: str

    protected_players: list[SquadStrategyPlayer] = Field(
        default_factory=list,
    )

    players_to_keep: list[SquadStrategyPlayer] = Field(
        default_factory=list,
    )

    players_to_monitor: list[SquadStrategyPlayer] = Field(
        default_factory=list,
    )

    players_to_sell: list[SquadStrategyPlayer] = Field(
        default_factory=list,
    )

    urgent_sales: list[SquadStrategyPlayer] = Field(
        default_factory=list,
    )

    high_risk_players: list[SquadStrategyPlayer] = Field(
        default_factory=list,
    )

    strengths: list[str] = Field(
        default_factory=list,
    )

    weaknesses: list[str] = Field(
        default_factory=list,
    )