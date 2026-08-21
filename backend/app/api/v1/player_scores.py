from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.player_score import PlayerScoreResponse
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)

router = APIRouter(
    prefix="/scores",
    tags=["Player Scores"],
)


@router.get(
    "/players/{player_id}",
    response_model=PlayerScoreResponse,
)
def get_player_score(
    player_id: int,
    db: Session = Depends(get_db),
):
    service = PlayerScoreService()

    result = service.get_player_score(
        db=db,
        player_id=player_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Jugador no encontrado.",
        )

    return result