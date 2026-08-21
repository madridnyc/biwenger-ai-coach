from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.league_market_intelligence import (
    LeagueMarketIntelligenceResponse,
)
from app.services.intelligence import (
    LeagueMarketIntelligenceService,
)

router = APIRouter(
    prefix="/league-market-intelligence",
    tags=["League Market Intelligence"],
)


@router.get(
    "/leagues/{league_id}",
    response_model=LeagueMarketIntelligenceResponse,
)
def get_league_market_intelligence(
    league_id: int,
    db: Session = Depends(get_db),
):
    service = LeagueMarketIntelligenceService()

    result = service.get_market_intelligence(
        db=db,
        league_id=league_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Liga no encontrada.",
        )

    return result