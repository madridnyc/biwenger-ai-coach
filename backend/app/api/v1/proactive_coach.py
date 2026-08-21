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
from app.schemas.proactive_coach import (
    ProactiveCoachBriefResponse,
)
from app.services.ai_coach.proactive_coach_service import (
    ProactiveCoachService,
)


router = APIRouter(
    prefix="/ai-coach",
    tags=["AI Coach"],
)


@router.get(
    "/members/{league_member_id}/proactive-brief",
    response_model=ProactiveCoachBriefResponse,
)
def get_proactive_coach_brief(
    league_member_id: int,
    maximum_actions: int = Query(
        default=5,
        ge=1,
        le=10,
    ),
    _league_member: LeagueMember = Depends(get_owned_league_member),
    db: Session = Depends(get_db),
) -> ProactiveCoachBriefResponse:
    service = ProactiveCoachService()

    result = service.build_brief(
        db=db,
        league_member_id=league_member_id,
        maximum_actions=maximum_actions,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "No se pudo generar el resumen "
                "proactivo para este miembro "
                "de liga."
            ),
        )

    return result
