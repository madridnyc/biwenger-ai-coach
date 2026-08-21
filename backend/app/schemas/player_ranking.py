from pydantic import BaseModel


class PlayerRankingItem(BaseModel):
    position: int
    player_id: int
    player_name: str

    score: int
    grade: str

    confidence: float = 0.0
    data_phase: str = "unknown"

    action: str
    recommendation_level: str = "hold_cautious"


class PlayerRankingResponse(BaseModel):
    total: int
    limit: int
    action_filter: str | None

    players: list[PlayerRankingItem]