from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


AICoachConclusionType = Literal[
    "maintain_plan",
    "change_lineup",
    "protect_player",
    "monitor_player",
    "sell_player",
    "buy_player",
    "execute_transfer",
    "avoid_transfer",
    "preserve_balance",
    "review_risk",
    "general_advice",
]


AICoachConclusionPriority = Literal[
    "low",
    "medium",
    "high",
    "critical",
]


class AICoachEvidence(BaseModel):
    source: str
    description: str

    value: Any | None = None
    weight: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
    )


class AICoachConclusion(BaseModel):
    conclusion_type: AICoachConclusionType

    title: str
    recommendation: str
    explanation: str

    priority: AICoachConclusionPriority
    priority_score: float = Field(
        ge=0.0,
        le=100.0,
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
    )

    expected_impact: float = 0.0

    player_ids: list[int] = Field(
        default_factory=list,
    )

    evidence: list[AICoachEvidence] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )


class AICoachReasoningResult(BaseModel):
    summary: str

    conclusions: list[AICoachConclusion] = Field(
        default_factory=list,
    )

    tools_used: list[str] = Field(
        default_factory=list,
    )

    overall_confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    requires_attention: bool = False

    related_player_ids: list[int] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )