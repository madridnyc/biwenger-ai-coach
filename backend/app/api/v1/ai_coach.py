from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from app.api.dependencies.access import get_owned_league_member
from app.database.database import get_db
from app.models.league_member import LeagueMember
from app.schemas.ai_coach import (
    AICoachChatRequest,
    AICoachChatResponse,
)
from app.services.ai_coach import (
    AICoachService,
)


router = APIRouter(
    prefix="/ai-coach",
    tags=["AI Coach"],
)


@router.post(
    "/members/{league_member_id}/chat",
    response_model=AICoachChatResponse,
)
def chat_with_ai_coach(
    league_member_id: int,
    request: AICoachChatRequest,
    _league_member: LeagueMember = Depends(get_owned_league_member),
    db: Session = Depends(get_db),
) -> AICoachChatResponse:
    service = AICoachService()

    result = service.chat(
        db=db,
        league_member_id=league_member_id,
        message=request.message,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "No se pudo generar una respuesta "
                "para este miembro de liga."
            ),
        )

    return result
