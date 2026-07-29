from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.league import LeagueCreate, LeagueResponse, LeagueUpdate
from app.services.league_service import LeagueService

router = APIRouter(
    prefix="/leagues",
    tags=["Leagues"],
)

service = LeagueService()


@router.get("/", response_model=list[LeagueResponse])
def list_leagues(db: Session = Depends(get_db)):
    return service.list_leagues(db)


@router.get("/{league_id}", response_model=LeagueResponse)
def get_league(
    league_id: int,
    db: Session = Depends(get_db),
):
    league = service.get_league(db, league_id)

    if league is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="League not found",
        )

    return league


@router.post(
    "/",
    response_model=LeagueResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_league(
    data: LeagueCreate,
    db: Session = Depends(get_db),
):
    return service.create_league(db, data)


@router.put("/{league_id}", response_model=LeagueResponse)
def update_league(
    league_id: int,
    data: LeagueUpdate,
    db: Session = Depends(get_db),
):
    league = service.update_league(db, league_id, data)

    if league is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="League not found",
        )

    return league


@router.delete("/{league_id}")
def delete_league(
    league_id: int,
    db: Session = Depends(get_db),
):
    deleted = service.delete_league(db, league_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="League not found",
        )

    return {"deleted": True}