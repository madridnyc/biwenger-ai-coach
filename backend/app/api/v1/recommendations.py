from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.recommendation_engine import (
    RecommendationEngineResponse,
)
from app.services.recommendation import (
    RecommendationEngineService,
)

router = APIRouter(
    prefix="/recommendations",
    tags=["Recommendations"],
)


@router.get(
    "/players/{player_id}",
    response_model=RecommendationEngineResponse,
)
def get_player_recommendation(
    player_id: int,
    db: Session = Depends(get_db),
):
    service = RecommendationEngineService()

    recommendation = service.get_player_recommendation(
        db=db,
        player_id=player_id,
    )

    if recommendation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Jugador no encontrado.",
        )

    return recommendation