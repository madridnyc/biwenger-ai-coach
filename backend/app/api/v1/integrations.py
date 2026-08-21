from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.database.database import get_db
from app.models.user import User
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerConnectionError,
    BiwengerRequestError,
)
from app.schemas.integration import (
    BiwengerConnectRequest,
    BiwengerConnectResponse,
    ConnectorProvider,
    DisconnectResponse,
    IntegrationListResponse,
)
from app.services.integration_service import IntegrationService


router = APIRouter(prefix="/integrations", tags=["Integrations"])


@router.get("", response_model=IntegrationListResponse)
def list_integrations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IntegrationListResponse:
    return IntegrationService().list_for_user(db, user=current_user)


@router.post(
    "/biwenger/connect",
    response_model=BiwengerConnectResponse,
)
def connect_biwenger(
    request: BiwengerConnectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BiwengerConnectResponse:
    try:
        return IntegrationService().connect_biwenger(
            db,
            user=current_user,
            request=request,
        )
    except BiwengerAuthenticationError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Biwenger rechazó el correo o la contraseña.",
        ) from error
    except (BiwengerConnectionError, BiwengerRequestError) as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(error),
        ) from error
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error


@router.delete(
    "/{provider}",
    response_model=DisconnectResponse,
)
def disconnect_integration(
    provider: ConnectorProvider,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DisconnectResponse:
    disconnected = IntegrationService().disconnect(
        db,
        user=current_user,
        provider=provider,
    )
    return DisconnectResponse(
        disconnected=disconnected,
        provider=provider,
    )
