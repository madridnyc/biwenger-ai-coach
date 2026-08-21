from datetime import datetime

from pydantic import BaseModel

from app.schemas.coach_action import (
    CoachActionPrioritizationResponse,
)
from app.schemas.coach_notification import (
    CoachNotificationResponse,
)
from app.schemas.coach_plan import CoachPlanResponse
from app.schemas.coach_plan_diff import (
    CoachPlanDiffResponse,
)


class CoachOrchestrationResponse(BaseModel):
    league_member_id: int
    generated_at: datetime

    plan: CoachPlanResponse
    diff: CoachPlanDiffResponse
    notifications: CoachNotificationResponse
    prioritized_actions: CoachActionPrioritizationResponse

    summary: str
    requires_attention: bool