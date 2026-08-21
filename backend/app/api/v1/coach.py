from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.api.dependencies.access import get_owned_league_member
from app.database.database import get_db
from app.models.league_member import LeagueMember
from app.schemas.coach_daily_summary import (
    CoachDailySummaryResponse,
)
from app.schemas.coach_orchestration import (
    CoachOrchestrationResponse,
)
from app.schemas.coach_plan_diff import (
    PlanChangeSeverity,
)
from app.services.planning.coach_daily_summary_service import (
    CoachDailySummaryService,
)
from app.services.planning.coach_orchestrator import (
    CoachOrchestrator,
)


router = APIRouter(
    prefix="/coach",
    tags=["Automatic Coach"],
)


@router.get(
    "/members/{league_member_id}/daily-plan",
    response_model=CoachOrchestrationResponse,
)
def get_daily_coach_plan(
    league_member_id: int,
    transfer_limit: int = Query(
        default=5,
        ge=1,
        le=20,
    ),
    exclude_injured: bool = Query(
        default=True,
    ),
    minimum_severity: PlanChangeSeverity = Query(
        default="medium",
    ),
    maximum_actions: int = Query(
        default=10,
        ge=1,
        le=30,
    ),
    _league_member: LeagueMember = Depends(get_owned_league_member),
    db: Session = Depends(get_db),
) -> CoachOrchestrationResponse:
    service = CoachOrchestrator()

    result = service.build_daily_coach_response(
        db=db,
        league_member_id=league_member_id,
        transfer_limit=transfer_limit,
        exclude_injured=exclude_injured,
        minimum_severity=minimum_severity,
        maximum_actions=maximum_actions,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    return result


@router.get(
    "/members/{league_member_id}/daily-summary",
    response_model=CoachDailySummaryResponse,
)
def get_daily_coach_summary(
    league_member_id: int,
    transfer_limit: int = Query(
        default=5,
        ge=1,
        le=20,
    ),
    exclude_injured: bool = Query(
        default=True,
    ),
    minimum_severity: PlanChangeSeverity = Query(
        default="medium",
    ),
    maximum_actions: int = Query(
        default=5,
        ge=1,
        le=15,
    ),
    _league_member: LeagueMember = Depends(get_owned_league_member),
    db: Session = Depends(get_db),
) -> CoachDailySummaryResponse:
    orchestrator = CoachOrchestrator()

    orchestration = (
        orchestrator.build_daily_coach_response(
            db=db,
            league_member_id=league_member_id,
            transfer_limit=transfer_limit,
            exclude_injured=exclude_injured,
            minimum_severity=minimum_severity,
            maximum_actions=maximum_actions,
        )
    )

    if orchestration is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    summary_service = CoachDailySummaryService()

    return summary_service.build(
        orchestration=orchestration,
    )
