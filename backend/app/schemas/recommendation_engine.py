from pydantic import BaseModel


class RecommendationMetric(BaseModel):
    name: str
    value: float | int | str | bool | None


class RecommendationEngineResponse(BaseModel):
    player_id: int
    player_name: str

    action: str
    recommendation_level: str = "hold_cautious"

    score: int
    grade: str = "E"

    confidence: float
    data_phase: str = "unknown"

    summary: str = ""

    reasons: list[str]
    metrics: list[RecommendationMetric]