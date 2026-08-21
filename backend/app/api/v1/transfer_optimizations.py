from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.transfer_optimization import (
    TransferOptimizationResponse,
)
from app.services.decision import TransferOptimizer

router = APIRouter(
    prefix="/transfer-optimizations",
    tags=["Transfer Optimizations"],
)


@router.get(
    "/members/{league_member_id}",
    response_model=TransferOptimizationResponse,
)
def optimize_transfers(
    league_member_id: int,
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
    ),
    same_position_only: bool = Query(
        default=True,
    ),
    db: Session = Depends(get_db),
):
    service = TransferOptimizer()

    result = service.optimize(
        db=db,
        league_member_id=league_member_id,
        limit=limit,
        same_position_only=same_position_only,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    return result