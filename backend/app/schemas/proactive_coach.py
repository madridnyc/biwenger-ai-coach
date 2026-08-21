from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.ai_coach import (
    AICoachConclusionResponse,
)


class ProactiveCoachBriefResponse(BaseModel):
    league_member_id: int
    generated_at: datetime

    headline: str
    summary: str

    requires_attention: bool
    overall_confidence: float = Field(
        ge=0.0,
        le=1.0,
    )

    primary_action: (
        AICoachConclusionResponse | None
    ) = None

    actions: list[
        AICoachConclusionResponse
    ] = Field(
        default_factory=list,
    )

    tools_used: list[str] = Field(
        default_factory=list,
    )

    related_player_ids: list[int] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )