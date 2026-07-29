from fastapi import FastAPI

from app.config.settings import settings
from app.database.database import Base, engine

from app.models import Competition, Player

from app.api.v1.health import router as health_router
from app.api.v1.system import router as system_router
from app.api.v1.players import router as players_router
from app.api.v1.competitions import router as competitions_router
from app.api.v1.leagues import router as leagues_router
from app.api.v1.teams import router as teams_router
from app.api.v1.sync import router as sync_router


# Crear tablas
# Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)


# Routers
app.include_router(health_router)
app.include_router(system_router)
app.include_router(players_router)
app.include_router(competitions_router)
app.include_router(leagues_router)
app.include_router(teams_router)
app.include_router(sync_router)


@app.get("/", tags=["Root"])
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online",
    }