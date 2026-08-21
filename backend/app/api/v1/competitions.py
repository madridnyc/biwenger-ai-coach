from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException

from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_superuser
from app.database.database import get_db
from app.models.user import User

from app.schemas.competition import (
    CompetitionCreate,
    CompetitionResponse,
)

from app.services.competition_service import CompetitionService

router = APIRouter(
    prefix="/competitions",
    tags=["Competitions"],
)

service = CompetitionService()


@router.get("/", response_model=list[CompetitionResponse])
def list_competitions(db: Session = Depends(get_db)):
    return service.list(db)


@router.get("/{competition_id}", response_model=CompetitionResponse)
def get_competition(
    competition_id: int,
    db: Session = Depends(get_db),
):
    competition = service.get(db, competition_id)

    if not competition:
        raise HTTPException(404, "Competition not found")

    return competition


@router.post("/", response_model=CompetitionResponse)
def create_competition(
    data: CompetitionCreate,
    _superuser: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
):
    return service.create(db, data)


@router.delete("/{competition_id}")
def delete_competition(
    competition_id: int,
    _superuser: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
):
    deleted = service.delete(db, competition_id)

    if not deleted:
        raise HTTPException(404, "Competition not found")

    return {"deleted": True}
