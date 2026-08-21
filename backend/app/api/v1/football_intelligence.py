from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies.access import get_owned_league_member
from app.database.database import get_db
from app.models.league_member import LeagueMember
from app.schemas.football_intelligence import (
    FootballIntelligenceResponse,
)
from app.services.intelligence import (
    FootballIntelligenceService,
)

router = APIRouter(
    prefix="/intelligence",
    tags=["Football Intelligence"],
)


@router.get(
    "/members/{league_member_id}",
    response_model=FootballIntelligenceResponse,
)
def get_football_intelligence(
    league_member_id: int,
    transfer_limit: int = Query(
        default=5,
        ge=1,
        le=50,
    ),
    same_position_only: bool = Query(
        default=True,
    ),
    _league_member: LeagueMember = Depends(get_owned_league_member),
    db: Session = Depends(get_db),
):
    service = FootballIntelligenceService()

    result = service.get_intelligence(
        db=db,
        league_member_id=league_member_id,
        transfer_limit=transfer_limit,
        same_position_only=same_position_only,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    return result
