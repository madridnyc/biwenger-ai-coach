from typing import Literal

from pydantic import BaseModel


PlanChangeSeverity = Literal[
    "low",
    "medium",
    "high",
    "critical",
]


class PlanChange(BaseModel):
    change_type: str
    severity: PlanChangeSeverity

    title: str
    message: str

    old_value: str | int | float | bool | list[str] | None = None
    new_value: str | int | float | bool | list[str] | None = None


class CoachPlanDiffResponse(BaseModel):
    league_member_id: int

    has_changes: bool
    changes_count: int
    highest_severity: PlanChangeSeverity | None

    changes: list[PlanChange]