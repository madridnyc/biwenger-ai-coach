from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.player_role import PlayerRoleResponse
from app.services.player_role import PlayerRoleService


router = APIRouter(
    prefix="/player-roles",
    tags=["Player Roles"],
)

service = PlayerRoleService()


@router.get(
    "/players/{player_id}",
    response_model=PlayerRoleResponse,
)
def get_player_role(
    player_id: int,
    db: Session = Depends(get_db),
) -> PlayerRoleResponse:
    result = service.get_player_role(
        db=db,
        player_id=player_id,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Jugador no encontrado.",
        )

    return result