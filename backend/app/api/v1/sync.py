from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_superuser, get_current_user
from app.config.settings import settings
from app.database.database import get_db
from app.models.user import User
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerClient,
    BiwengerConnectionError,
    BiwengerRequestError,
)
from app.providers.mock import MockBiwengerProvider
from app.schemas.real_biwenger_sync import RealBiwengerSyncResponse
from app.schemas.sync import SyncResponse
from app.services.biwenger import RealBiwengerDataService, RealBiwengerSyncService
from app.services.biwenger.context import resolve_biwenger_context
from app.services.integration_service import (
    IntegrationNotConnectedError,
    IntegrationService,
)
from app.services.sync_service import SyncService


router = APIRouter(prefix="/sync", tags=["Sync"])


def _resolve_biwenger_context(account_response):
    """Backward-compatible helper used by diagnostics and unit tests."""
    context = resolve_biwenger_context(
        account_response,
        preferred_league_id=settings.BIWENGER_LEAGUE_ID,
        preferred_user_id=settings.BIWENGER_USER_ID,
        default_competition=settings.BIWENGER_COMPETITION,
        default_score_id=settings.BIWENGER_SCORE_ID,
    )
    context.pop("available_leagues", None)
    return context


@router.post("/mock", response_model=SyncResponse)
def synchronize_mock_data(
    _superuser: User = Depends(get_current_superuser),
    db: Session = Depends(get_db),
) -> SyncResponse:
    return SyncService(MockBiwengerProvider()).synchronize(db)


@router.post("/real", response_model=RealBiwengerSyncResponse)
def synchronize_real_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RealBiwengerSyncResponse:
    """Synchronize the authenticated user's connected Biwenger account."""
    try:
        context = IntegrationService().get_biwenger_context(
            db,
            user=current_user,
        )

        with BiwengerClient(
            email=context["email"],
            password=context["password"],
        ) as client:
            client.login()
            real_data = RealBiwengerDataService(client).get_real_data(
                user_id=context["user_id"],
                league_id=context["league_id"],
                competition=context["competition"],
                score_id=context["score_id"],
            )

        return RealBiwengerSyncService().synchronize(
            db,
            real_data=real_data,
            user=current_user,
        )
    except IntegrationNotConnectedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except BiwengerAuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except (BiwengerConnectionError, BiwengerRequestError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
