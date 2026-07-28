from fastapi import APIRouter

from app.config.settings import settings

router = APIRouter(prefix="/system", tags=["System"])


@router.get("")
def system_info():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "debug": settings.DEBUG
    }