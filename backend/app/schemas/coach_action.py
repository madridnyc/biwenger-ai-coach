from typing import Literal

from pydantic import BaseModel


CoachActionUrgency = Literal[
    "low",
    "medium",
    "high",
    "critical",
]


class CoachAction(BaseModel):
    rank: int

    action_type: str
    source: str

    title: str
    instruction: str
    explanation: str

    priority_score: float
    confidence: float
    expected_impact: float | None

    urgency: CoachActionUrgency

    player_id: int | None = None
    player_name: str | None = None

    related_players: list[str] = []


class CoachActionPrioritizationResponse(BaseModel):
    league_member_id: int

    actions_count: int
    maximum_actions: int

    highest_priority_score: float | None

    top_actions: list[CoachAction]