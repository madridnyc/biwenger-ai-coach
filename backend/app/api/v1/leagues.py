from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.access import get_accessible_league
from app.api.dependencies.auth import get_current_superuser, get_current_user
from app.database.database import get_db
from app.models.league import League
from app.models.league_member import LeagueMember
from app.models.user import User
from app.schemas.league import LeagueCreate, LeagueResponse, LeagueUpdate
from app.services.league_service import LeagueService

router = APIRouter(
    prefix="/leagues",
    tags=["Leagues"],
)

service = LeagueService()


@router.get("/", response_model=list[LeagueResponse])
def list_leagues(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_superuser:
        return (
            db.query(League)
            .join(LeagueMember)
            .filter(LeagueMember.user_id == current_user.id)
            .order_by(League.id)
            .all()
        )
    return service.list_leagues(db)


@router.get("/{league_id}", response_model=LeagueResponse)
def get_league(
    league_id: int,
    _league: League = Depends(get_accessible_league),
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
    _superuser: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
):
    return service.create_league(db, data)


@router.put("/{league_id}", response_model=LeagueResponse)
def update_league(
    league_id: int,
    data: LeagueUpdate,
    _superuser: User = Depends(get_current_superuser),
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
    _superuser: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
):
    deleted = service.delete_league(db, league_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="League not found",
        )

    return {"deleted": True}
