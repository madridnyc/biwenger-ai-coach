from fastapi import APIRouter

from app.config.settings import settings

router = APIRouter(
    prefix="/system",
    tags=["System"],
)


@router.get("/")
def system():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }