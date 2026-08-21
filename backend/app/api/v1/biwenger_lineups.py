from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from app.database.database import get_db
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
    db: Session = Depends(get_db),
) -> BiwengerLineupPreviewResponse:
    service = BiwengerLineupService()

    try:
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
    db: Session = Depends(get_db),
) -> BiwengerCurrentLineupResponse:
    service = BiwengerLineupService()

    try:
        return service.get_current(
            db=db,
        )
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
    db: Session = Depends(get_db),
) -> BiwengerLineupSaveResponse:
    service = BiwengerLineupService()

    try:
        return service.save(
            db=db,
            request=request,
        )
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
