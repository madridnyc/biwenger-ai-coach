from app.database.database import Base
from app.database.database import engine

# Importar los modelos para que SQLAlchemy los registre
from app.database import models

Base.metadata.create_all(bind=engine)

from fastapi import FastAPI

from app.config.settings import settings
from app.routers.health import router as health_router
from app.routers.system import router as system_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)

app.include_router(health_router)
app.include_router(system_router)


@app.get("/")
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online",
    }