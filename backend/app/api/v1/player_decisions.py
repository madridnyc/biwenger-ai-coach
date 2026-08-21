from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.player_decision import (
    PlayerDecisionResponse,
)
from app.services.decision_engine import (
    FootballDecisionEngineService,
)


router = APIRouter(
    prefix="/decisions",
    tags=["Player Decisions"],
)


@router.get(
    "/players/{player_id}",
    response_model=PlayerDecisionResponse,
)
def get_player_decision(
    player_id: int,
    db: Session = Depends(get_db),
) -> PlayerDecisionResponse:
    service = FootballDecisionEngineService()

    result = service.get_player_decision(
        db=db,
        player_id=player_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Jugador no encontrado.",
        )

    return result