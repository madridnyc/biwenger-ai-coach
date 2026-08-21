from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.lineup_optimization import (
    LineupOptimizationResponse,
)
from app.services.lineup import LineupOptimizer

router = APIRouter(
    prefix="/lineup-optimizations",
    tags=["Lineup Optimizations"],
)


@router.get(
    "/members/{league_member_id}",
    response_model=LineupOptimizationResponse,
)
def optimize_lineup(
    league_member_id: int,
    exclude_injured: bool = Query(
        default=True,
    ),
    alternatives_limit: int = Query(
        default=3,
        ge=0,
        le=10,
    ),
    db: Session = Depends(get_db),
):
    service = LineupOptimizer()

    result = service.optimize(
        db=db,
        league_member_id=league_member_id,
        exclude_injured=exclude_injured,
        alternatives_limit=alternatives_limit,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    return result