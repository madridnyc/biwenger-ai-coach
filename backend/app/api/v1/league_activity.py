from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from app.api.dependencies.access import get_owned_league_member
from app.database.database import get_db
from app.models.league_member import LeagueMember
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerClient,
    BiwengerConnectionError,
)
from app.schemas.league_activity import (
    LeagueActivitySyncResponse,
)
from app.services.intelligence.league_activity_sync_service import (
    LeagueActivitySyncService,
)
from app.services.integration_service import (
    IntegrationNotConnectedError,
    IntegrationService,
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
    league_member: LeagueMember = Depends(get_owned_league_member),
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

    try:
        context = IntegrationService().get_biwenger_context(
            db,
            user=league_member.user,
        )
        if context["league_id"] != league.external_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La liga no coincide con la conexión de Biwenger.",
            )

        with BiwengerClient(
            email=context["email"],
            password=context["password"],
        ) as client:
            client.login()

            home_data = client.get_home_data(
                user_id=context["user_id"],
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

    except IntegrationNotConnectedError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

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
