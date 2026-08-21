from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.player_analytics import PlayerAnalyticsResponse
from app.services.analytics import PlayerAnalyticsService

router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get(
    "/players/{player_id}",
    response_model=PlayerAnalyticsResponse,
)
def get_player_analytics(
    player_id: int,
    db: Session = Depends(get_db),
):
    service = PlayerAnalyticsService()

    analytics = service.get_player_analytics(
        db=db,
        player_id=player_id,
    )

    if analytics is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Jugador no encontrado.",
        )

    return analytics