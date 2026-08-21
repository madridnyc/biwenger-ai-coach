from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.player_prediction import (
    PlayerPredictionResponse,
)
from app.services.prediction import (
    PlayerPredictionService,
)

router = APIRouter(
    prefix="/predictions",
    tags=["Predictions"],
)


@router.get(
    "/players/{player_id}",
    response_model=PlayerPredictionResponse,
)
def predict_player(
    player_id: int,
    db: Session = Depends(get_db),
):
    service = PlayerPredictionService()

    prediction = service.predict_player(
        db=db,
        player_id=player_id,
    )

    if prediction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Jugador no encontrado.",
        )

    return prediction