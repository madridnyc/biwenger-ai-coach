from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RivalProfileResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    league_member_id: int

    transfers_count: int
    purchases_count: int
    sales_count: int

    total_purchase_spending: int
    total_sales_income: int

    average_purchase_price: float
    average_sale_price: float

    aggressiveness: float
    activity_level: float
    spending_index: float
    liquidity_index: float
    risk_index: float
    speculation_index: float

    preferred_position: str | None
    profile_type: str

    confidence: float
    analyzed_transfers_count: int

    first_transfer_at: datetime | None
    last_transfer_at: datetime | None
    calculated_at: datetime