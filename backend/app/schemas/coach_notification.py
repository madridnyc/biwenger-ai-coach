from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.coach_plan_diff import PlanChangeSeverity


NotificationCategory = Literal[
    "lineup",
    "captain",
    "goalscorer",
    "market",
    "performance",
    "warning",
    "general",
]


class CoachNotificationItem(BaseModel):
    change_type: str
    category: NotificationCategory
    severity: PlanChangeSeverity

    title: str
    message: str
    instruction: str

    old_value: str | int | float | bool | list[str] | None = None
    new_value: str | int | float | bool | list[str] | None = None


class CoachNotificationResponse(BaseModel):
    league_member_id: int
    generated_at: datetime

    should_notify: bool
    minimum_severity: PlanChangeSeverity

    notifications_count: int
    highest_severity: PlanChangeSeverity | None

    title: str
    summary: str

    notifications: list[CoachNotificationItem]