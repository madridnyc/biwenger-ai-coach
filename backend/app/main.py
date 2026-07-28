from fastapi import FastAPI

from app.config.settings import settings
from app.routers import health, system

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

app.include_router(health.router)
app.include_router(system.router)


@app.get("/")
def root():
    return {
        "project": settings.APP_NAME,
        "status": "online"
    }