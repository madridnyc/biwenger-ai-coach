from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.fixture import (
    FixtureListResponse,
    FixtureResponse,
)
from app.schemas.fixture_context import (
    PlayerFixtureContextResponse,
)
from app.services.fixtures import (
    FixtureQueryService,
    PlayerFixtureContextService,
)


router = APIRouter(
    prefix="/fixtures",
    tags=["Fixture Intelligence"],
)


@router.get(
    "",
    response_model=FixtureListResponse,
)
def get_fixtures(
    competition_id: int | None = Query(
        default=None,
        ge=1,
    ),
    team_id: int | None = Query(
        default=None,
        ge=1,
    ),
    fixture_status: str | None = Query(
        default=None,
        alias="status",
    ),
    upcoming_only: bool = Query(
        default=False,
    ),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    offset: int = Query(
        default=0,
        ge=0,
    ),
    db: Session = Depends(get_db),
) -> FixtureListResponse:
    service = FixtureQueryService()

    return service.get_fixtures(
        db=db,
        competition_id=competition_id,
        team_id=team_id,
        status=fixture_status,
        upcoming_only=upcoming_only,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{fixture_id}",
    response_model=FixtureResponse,
)
def get_fixture(
    fixture_id: int,
    db: Session = Depends(get_db),
) -> FixtureResponse:
    service = FixtureQueryService()

    result = service.get_fixture(
        db=db,
        fixture_id=fixture_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Partido no encontrado.",
        )

    return result


@router.get(
    "/teams/{team_id}/next",
    response_model=FixtureResponse,
)
def get_team_next_fixture(
    team_id: int,
    db: Session = Depends(get_db),
) -> FixtureResponse:
    service = FixtureQueryService()

    result = service.get_next_fixture_for_team(
        db=db,
        team_id=team_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "No se encontró un próximo partido "
                "para el equipo."
            ),
        )

    return result


@router.get(
    "/players/{player_id}/context",
    response_model=PlayerFixtureContextResponse,
)
def get_player_fixture_context(
    player_id: int,
    db: Session = Depends(get_db),
) -> PlayerFixtureContextResponse:
    service = PlayerFixtureContextService()

    result = service.get_player_context(
        db=db,
        player_id=player_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "Jugador no encontrado o sin próximo "
                "partido disponible."
            ),
        )

    return result