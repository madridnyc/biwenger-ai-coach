from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.squad_analysis import SquadAnalysisResponse
from app.services.squad import SquadAnalysisService

router = APIRouter(
    prefix="/squads",
    tags=["Squads"],
)


@router.get(
    "/members/{league_member_id}/analysis",
    response_model=SquadAnalysisResponse,
)
def get_squad_analysis(
    league_member_id: int,
    db: Session = Depends(get_db),
):
    service = SquadAnalysisService()

    analysis = service.get_squad_analysis(
        db=db,
        league_member_id=league_member_id,
    )

    if analysis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    return analysis