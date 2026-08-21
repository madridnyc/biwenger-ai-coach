from pydantic import BaseModel

from app.schemas.coach_plan import CoachPlanResponse
from app.schemas.coach_plan_diff import CoachPlanDiffResponse


class PlanningResultResponse(BaseModel):
    plan: CoachPlanResponse
    diff: CoachPlanDiffResponse