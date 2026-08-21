from pydantic import BaseModel


class TransferSimulationPlayer(BaseModel):
    player_id: int
    player_name: str
    position: str
    price: int
    score: int
    grade: str


class TransferSimulationResponse(BaseModel):
    league_member_id: int

    sold_player: TransferSimulationPlayer
    purchased_player: TransferSimulationPlayer

    current_balance: int
    sale_price: int
    purchase_price: int
    balance_after_transfer: int

    current_squad_value: int
    projected_squad_value: int

    current_average_score: float
    projected_average_score: float
    score_change: float

    financially_viable: bool
    same_position: bool

    decision: str
    reasons: list[str]