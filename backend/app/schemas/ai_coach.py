from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


AICoachIntent = Literal[
    "daily_plan",
    "lineup",
    "captain",
    "goalscorer",
    "transfers",
    "sell",
    "balance",
    "risks",
    "help",
    "unknown",
]


class AICoachChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=1000,
    )


class AICoachSuggestedQuestion(BaseModel):
    label: str
    message: str


class AICoachRelatedPlayer(BaseModel):
    player_id: int
    player_name: str


class AICoachEvidenceResponse(BaseModel):
    source: str
    description: str

    value: Any = None
    weight: float = 0.0


class AICoachConclusionResponse(BaseModel):
    conclusion_type: str

    title: str
    recommendation: str
    explanation: str

    priority: str
    priority_score: float

    confidence: float = Field(
        ge=0.0,
        le=1.0,
    )

    expected_impact: float

    player_ids: list[int] = Field(
        default_factory=list,
    )

    evidence: list[
        AICoachEvidenceResponse
    ] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )


class AICoachChatResponse(BaseModel):
    league_member_id: int
    generated_at: datetime

    message: str
    intent: AICoachIntent

    confidence: float = Field(
        ge=0.0,
        le=1.0,
    )

    related_player_ids: list[int] = Field(
        default_factory=list,
    )

    related_players: list[
        AICoachRelatedPlayer
    ] = Field(
        default_factory=list,
    )

    suggestions: list[
        AICoachSuggestedQuestion
    ] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )