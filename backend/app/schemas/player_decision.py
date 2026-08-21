from pydantic import BaseModel


class DecisionFactorResponse(BaseModel):
    name: str
    value: float | int | str | bool | None
    impact: str
    reason: str


class PlayerDecisionResponse(BaseModel):
    player_id: int
    player_name: str

    decision: str
    priority: int

    score: int
    grade: str

    confidence: float
    data_phase: str

    risk_score: int
    risk_level: str

    potential_score: int
    potential_level: str

    opportunity_score: int
    opportunity_level: str

    market_state: str

    current_price: int
    fantasy_price: int
    price_increment: int

    expected_profit: int
    expected_roi_percentage: float
    expected_days: int | None

    summary: str
    reasons: list[str]
    warnings: list[str]
    factors: list[DecisionFactorResponse]