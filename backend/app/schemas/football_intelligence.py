from pydantic import BaseModel

from app.schemas.player_prediction import PlayerPredictionResponse
from app.schemas.squad_analysis import SquadAnalysisResponse
from app.schemas.transfer_optimization import (
    TransferOptimizationResponse,
)


class FootballIntelligenceSummary(BaseModel):
    overall_rating: str
    status: str
    confidence: float

    players_analyzed: int
    rising_players: int
    falling_players: int
    injured_players: int

    recommended_transfers_count: int


class FootballIntelligenceResponse(BaseModel):
    league_member_id: int

    squad_analysis: SquadAnalysisResponse
    transfer_optimization: TransferOptimizationResponse

    player_predictions: list[PlayerPredictionResponse]

    summary: FootballIntelligenceSummary