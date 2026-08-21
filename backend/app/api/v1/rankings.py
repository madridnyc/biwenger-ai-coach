from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.player_ranking import PlayerRankingResponse
from app.services.ranking import PlayerRankingService

router = APIRouter(
    prefix="/rankings",
    tags=["Rankings"],
)


@router.get(
    "/players",
    response_model=PlayerRankingResponse,
)
def get_player_ranking(
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
    ),
    action: Literal["buy", "hold", "sell"] | None = Query(
        default=None,
    ),
    db: Session = Depends(get_db),
):
    service = PlayerRankingService()

    return service.get_player_ranking(
        db=db,
        limit=limit,
        action=action,
    )