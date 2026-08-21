from pydantic import BaseModel


class PlayerScoreComponentResponse(BaseModel):
    name: str
    score: int
    maximum: int
    reason: str


class PlayerScoreResponse(BaseModel):
    player_id: int
    player_name: str

    score: int
    grade: str

    confidence: float = 0.0
    data_phase: str = "unknown"

    action: str = "hold"
    recommendation_level: str = "hold_cautious"

    components: list[PlayerScoreComponentResponse]