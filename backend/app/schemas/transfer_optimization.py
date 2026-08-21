from pydantic import BaseModel

from app.schemas.transfer_simulation import TransferSimulationResponse


class TransferOptimizationResponse(BaseModel):
    league_member_id: int
    combinations_evaluated: int
    viable_combinations: int
    limit: int
    same_position_only: bool

    recommendations: list[TransferSimulationResponse]