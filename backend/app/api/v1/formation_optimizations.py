from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies.access import get_owned_league_member
from app.database.database import get_db
from app.models.league_member import LeagueMember
from app.schemas.formation_optimization import (
    FormationOptimizationResponse,
)
from app.services.lineup import FormationOptimizer

router = APIRouter(
    prefix="/formation-optimizations",
    tags=["Formation Optimizations"],
)


@router.get(
    "/members/{league_member_id}",
    response_model=FormationOptimizationResponse,
)
def optimize_formation(
    league_member_id: int,
    exclude_injured: bool = Query(
        default=True,
    ),
    _league_member: LeagueMember = Depends(get_owned_league_member),
    db: Session = Depends(get_db),
):
    service = FormationOptimizer()

    result = service.optimize(
        db=db,
        league_member_id=league_member_id,
        exclude_injured=exclude_injured,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    return result
