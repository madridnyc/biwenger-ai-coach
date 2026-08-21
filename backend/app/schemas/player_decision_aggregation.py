from datetime import datetime

from pydantic import BaseModel


class AggregatedPlayerDecision(BaseModel):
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

    market_state: str

    expected_profit: int
    expected_roi_percentage: float
    expected_days: int | None

    summary: str
    warnings: list[str]


class PlayerDecisionAggregationResponse(BaseModel):
    league_member_id: int
    generated_at: datetime

    decisions_count: int

    buy_decisions_count: int
    hold_decisions_count: int
    sell_decisions_count: int

    highest_priority: int | None
    average_confidence: float

    top_decisions: list[AggregatedPlayerDecision]
    all_decisions: list[AggregatedPlayerDecision]