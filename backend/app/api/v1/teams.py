from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_superuser
from app.database.database import get_db
from app.models.user import User
from app.schemas.team import TeamCreate, TeamResponse, TeamUpdate
from app.services.team_service import (
    CompetitionNotFoundError,
    ExternalTeamIdAlreadyExistsError,
    TeamService,
)

router = APIRouter(
    prefix="/teams",
    tags=["Teams"],
)

service = TeamService()


@router.get("/", response_model=list[TeamResponse])
def list_teams(db: Session = Depends(get_db)):
    return service.list_teams(db)


@router.get("/{team_id}", response_model=TeamResponse)
def get_team(
    team_id: int,
    db: Session = Depends(get_db),
):
    team = service.get_team(db, team_id)

    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    return team


@router.post(
    "/",
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_team(
    data: TeamCreate,
    _superuser: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
):
    try:
        return service.create_team(db, data)

    except CompetitionNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )

    except ExternalTeamIdAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A team with this external_id already exists",
        )


@router.put("/{team_id}", response_model=TeamResponse)
def update_team(
    team_id: int,
    data: TeamUpdate,
    _superuser: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
):
    try:
        team = service.update_team(db, team_id, data)

    except CompetitionNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Competition not found",
        )

    except ExternalTeamIdAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A team with this external_id already exists",
        )

    if team is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    return team


@router.delete("/{team_id}")
def delete_team(
    team_id: int,
    _superuser: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
):
    deleted = service.delete_team(db, team_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    return {"deleted": True}
