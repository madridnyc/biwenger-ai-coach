from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.providers.mock import MockBiwengerProvider
from app.schemas.sync import SyncResponse
from app.services.sync_service import SyncService

router = APIRouter(
    prefix="/sync",
    tags=["Sync"],
)


@router.post(
    "/mock",
    response_model=SyncResponse,
)
def synchronize_mock_data(
    db: Session = Depends(get_db),
):
    provider = MockBiwengerProvider()
    service = SyncService(provider)

    return service.synchronize(db)