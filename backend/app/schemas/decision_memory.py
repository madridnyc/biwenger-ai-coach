from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


DecisionUserResponse = Literal[
    "pending",
    "accepted",
    "rejected",
    "ignored",
]

DecisionOutcome = Literal[
    "pending",
    "positive",
    "negative",
    "neutral",
]


class DecisionMemoryResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    league_member_id: int
    recommendation_id: int | None
    player_id: int | None

    decision_type: str
    action: str
    source: str

    user_response: str
    outcome: str

    confidence: float
    expected_impact: float | None
    actual_impact: float | None

    title: str
    reason: str
    context_data: str | None

    recommended_at: datetime
    responded_at: datetime | None
    evaluated_at: datetime | None

    created_at: datetime
    updated_at: datetime


class DecisionResponseUpdate(BaseModel):
    user_response: DecisionUserResponse


class DecisionOutcomeUpdate(BaseModel):
    outcome: DecisionOutcome
    actual_impact: float | None = None