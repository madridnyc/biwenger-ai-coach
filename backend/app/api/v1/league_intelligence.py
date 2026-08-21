from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.access import get_accessible_league
from app.database.database import get_db
from app.models.league import League
from app.schemas.league_intelligence import (
    LeagueIntelligenceResponse,
)
from app.services.intelligence import (
    LeagueIntelligenceService,
)

router = APIRouter(
    prefix="/league-intelligence",
    tags=["League Intelligence"],
)


@router.get(
    "/leagues/{league_id}",
    response_model=LeagueIntelligenceResponse,
)
def get_league_intelligence(
    league_id: int,
    _league: League = Depends(get_accessible_league),
    db: Session = Depends(get_db),
):
    service = LeagueIntelligenceService()

    result = service.get_league_intelligence(
        db=db,
        league_id=league_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Liga no encontrada.",
        )

    return result
