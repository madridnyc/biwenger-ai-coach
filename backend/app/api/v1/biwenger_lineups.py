from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.api.dependencies.access import ensure_owned_league_member
from app.api.dependencies.auth import get_current_user
from app.database.database import get_db
from app.models.user import User
from app.providers.biwenger.client import (
    BiwengerAuthenticationError,
    BiwengerConnectionError,
)
from app.schemas.biwenger_lineup import (
    BiwengerCurrentLineupResponse,
    BiwengerLineupPreviewResponse,
    BiwengerLineupRequest,
    BiwengerLineupSaveResponse,
)
from app.services.biwenger.lineup_service import (
    BiwengerLineupService,
)
from app.services.integration_service import (
    IntegrationNotConnectedError,
    IntegrationService,
)


router = APIRouter(
    prefix="/biwenger-lineups",
    tags=["Biwenger Lineups"],
)


@router.post(
    "/preview",
    response_model=BiwengerLineupPreviewResponse,
)
def preview_biwenger_lineup(
    request: BiwengerLineupRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BiwengerLineupPreviewResponse:
    service = BiwengerLineupService()

    try:
        ensure_owned_league_member(
            db=db,
            league_member_id=request.league_member_id,
            current_user=current_user,
        )
        return service.preview(
            db=db,
            request=request,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.get(
    "/current",
    response_model=BiwengerCurrentLineupResponse,
)
def get_current_biwenger_lineup(
    league_member_id: int = Query(..., ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BiwengerCurrentLineupResponse:
    service = BiwengerLineupService()

    try:
        ensure_owned_league_member(
            db=db,
            league_member_id=league_member_id,
            current_user=current_user,
        )
        context = IntegrationService().get_biwenger_context(
            db,
            user=current_user,
        )
        return service.get_current(
            db=db,
            league_member_id=league_member_id,
            context=context,
        )
    except IntegrationNotConnectedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except BiwengerAuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except BiwengerConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc


@router.post(
    "/save",
    response_model=BiwengerLineupSaveResponse,
)
def save_biwenger_lineup(
    request: BiwengerLineupRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BiwengerLineupSaveResponse:
    service = BiwengerLineupService()

    try:
        ensure_owned_league_member(
            db=db,
            league_member_id=request.league_member_id,
            current_user=current_user,
        )
        context = IntegrationService().get_biwenger_context(
            db,
            user=current_user,
        )
        return service.save(
            db=db,
            request=request,
            context=context,
        )
    except IntegrationNotConnectedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except BiwengerAuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except BiwengerConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
