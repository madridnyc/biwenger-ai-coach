from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.player import PlayerCreate, PlayerUpdate, PlayerResponse
from app.services.player_service import PlayerService

router = APIRouter(
    prefix="/players",
    tags=["Players"],
)


@router.get("/", response_model=list[PlayerResponse])
def list_players(db: Session = Depends(get_db)):
    service = PlayerService(db)
    return service.get_players()


@router.get("/{player_id}", response_model=PlayerResponse)
def get_player(player_id: int, db: Session = Depends(get_db)):
    service = PlayerService(db)

    player = service.get_player(player_id)

    if player is None:
        raise HTTPException(status_code=404, detail="Player not found")

    return player


@router.post("/", response_model=PlayerResponse, status_code=201)
def create_player(data: PlayerCreate, db: Session = Depends(get_db)):
    service = PlayerService(db)
    return service.create_player(data)


@router.put("/{player_id}", response_model=PlayerResponse)
def update_player(
    player_id: int,
    data: PlayerUpdate,
    db: Session = Depends(get_db),
):
    service = PlayerService(db)

    player = service.update_player(player_id, data)

    if player is None:
        raise HTTPException(status_code=404, detail="Player not found")

    return player


@router.delete("/{player_id}")
def delete_player(player_id: int, db: Session = Depends(get_db)):
    service = PlayerService(db)

    deleted = service.delete_player(player_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="Player not found")

    return {"success": True}