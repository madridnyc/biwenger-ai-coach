from datetime import datetime

from pydantic import BaseModel, Field


class PlayerPriceHistoryPoint(BaseModel):
    captured_at: datetime
    price: int = Field(ge=0)
    fantasy_price: int = Field(default=0, ge=0)
    price_increment: int = 0


class PlayerTransferHistoryItem(BaseModel):
    id: int
    executed_at: datetime
    price: int = Field(ge=0)
    transfer_type: str

    buyer_name: str
    seller_name: str


class PlayerHistoryResponse(BaseModel):
    player_id: int
    player_name: str

    price_history: list[PlayerPriceHistoryPoint]
    transfers: list[PlayerTransferHistoryItem]