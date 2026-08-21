from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.transfer_simulation import (
    TransferSimulationResponse,
)
from app.services.decision import TransferSimulator

router = APIRouter(
    prefix="/transfer-simulations",
    tags=["Transfer Simulations"],
)


@router.get(
    "",
    response_model=TransferSimulationResponse,
)
def simulate_transfer(
    league_member_id: int = Query(..., ge=1),
    squad_player_id: int = Query(..., ge=1),
    market_player_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
):
    service = TransferSimulator()

    result = service.simulate(
        db=db,
        league_member_id=league_member_id,
        squad_player_id=squad_player_id,
        market_player_id=market_player_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "No se pudo encontrar el miembro, "
                "el jugador de plantilla o el jugador de mercado."
            ),
        )

    return result