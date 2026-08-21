from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies.access import get_owned_league_member
from app.database.database import get_db
from app.models.league_member import LeagueMember
from app.schemas.lineup_selection import LineupSelectionResponse
from app.services.lineup import PlayerSelector

router = APIRouter(
    prefix="/lineup-selection",
    tags=["Lineup Selection"],
)


@router.get(
    "/members/{league_member_id}",
    response_model=LineupSelectionResponse,
)
def select_lineup_players(
    league_member_id: int,
    position: Literal[
        "goalkeeper",
        "defender",
        "midfielder",
        "forward",
    ] = Query(...),
    count: int = Query(
        default=1,
        ge=1,
        le=11,
    ),
    exclude_injured: bool = Query(
        default=True,
    ),
    _league_member: LeagueMember = Depends(get_owned_league_member),
    db: Session = Depends(get_db),
):
    service = PlayerSelector()

    try:
        result = service.select_players(
            db=db,
            league_member_id=league_member_id,
            position=position,
            count=count,
            exclude_injured=exclude_injured,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    return result
