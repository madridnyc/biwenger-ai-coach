from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.database.database import get_db
from app.models.league_member import LeagueMember
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerConnectionError,
    create_biwenger_client,
)
from app.schemas.league_activity import (
    LeagueActivitySyncResponse,
)
from app.services.intelligence.league_activity_sync_service import (
    LeagueActivitySyncService,
)


router = APIRouter(
    prefix="/league-activity",
    tags=["League Activity"],
)


@router.post(
    "/members/{league_member_id}/sync",
    response_model=LeagueActivitySyncResponse,
    status_code=status.HTTP_200_OK,
)
def synchronize_league_activity(
    league_member_id: int,
    db: Session = Depends(get_db),
) -> LeagueActivitySyncResponse:
    """
    Descarga el tablón reciente de Biwenger y sincroniza:

    - operaciones completadas;
    - adjudicaciones del mercado;
    - subastas;
    - pujas ganadoras;
    - pujas competidoras.

    Esta operación solo lee datos de Biwenger.
    """
    league_member = db.get(
        LeagueMember,
        league_member_id,
    )

    if league_member is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Miembro de liga no encontrado.",
        )

    if league_member.external_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "El miembro no tiene asociado un "
                "identificador externo de Biwenger."
            ),
        )

    league = league_member.league

    if league is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "El miembro no está asociado "
                "a una liga válida."
            ),
        )

    if league.external_id is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "La liga no tiene asociado un "
                "identificador externo de Biwenger."
            ),
        )

    missing_settings = (
        _get_missing_settings()
    )

    if missing_settings:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Faltan variables necesarias en backend/.env: "
                + ", ".join(
                    missing_settings
                )
            ),
        )

    context_user_id = (
        settings.BIWENGER_USER_ID
    )

    if context_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "BIWENGER_USER_ID no tiene "
                "un valor válido."
            ),
        )

    try:
        with create_biwenger_client() as client:
            client.login()

            home_data = client.get_home_data(
                user_id=context_user_id,
                league_id=league.external_id,
            )

        service = (
            LeagueActivitySyncService()
        )

        result = service.synchronize(
            db=db,
            league_member_id=(
                league_member_id
            ),
            home_data=home_data,
        )

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=(
                    "Miembro de liga no encontrado."
                ),
            )

        return result

    except HTTPException:
        raise

    except BiwengerAuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "No se ha podido iniciar sesión "
                f"en Biwenger: {error}"
            ),
        ) from error

    except BiwengerConnectionError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "No se ha podido consultar la "
                f"actividad de Biwenger: {error}"
            ),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Se produjo un error inesperado al "
                "sincronizar la actividad de la liga: "
                f"{type(error).__name__}: {error}"
            ),
        ) from error


def _get_missing_settings() -> list[str]:
    missing: list[str] = []

    if not settings.BIWENGER_EMAIL:
        missing.append(
            "BIWENGER_EMAIL"
        )

    if not settings.BIWENGER_PASSWORD:
        missing.append(
            "BIWENGER_PASSWORD"
        )

    if settings.BIWENGER_USER_ID is None:
        missing.append(
            "BIWENGER_USER_ID"
        )

    return missing