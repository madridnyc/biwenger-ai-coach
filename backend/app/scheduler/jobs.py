import logging

from app.core.constants import ProviderName
from app.database.database import SessionLocal
from app.providers.exceptions import ProviderError
from app.providers.mock import MockBiwengerProvider
from app.services.sync import SyncService

logger = logging.getLogger("uvicorn.error")


def run_mock_sync_job() -> None:
    """Ejecuta una sincronización periódica con datos simulados."""

    db = SessionLocal()

    try:
        provider = MockBiwengerProvider()

        service = SyncService(
            provider=provider,
            provider_name=ProviderName.MOCK_SCHEDULER,
        )

        result = service.synchronize(db)

        logger.info(
            "Sincronización automática completada: "
            "competitions_created=%s, "
            "competitions_updated=%s, "
            "teams_created=%s, "
            "teams_updated=%s, "
            "players_created=%s, "
            "players_updated=%s",
            result.competitions_created,
            result.competitions_updated,
            result.teams_created,
            result.teams_updated,
            result.players_created,
            result.players_updated,
        )

    except ProviderError:
        logger.exception(
            "La sincronización automática no pudo completarse."
        )

    except Exception:
        db.rollback()

        logger.exception(
            "Error inesperado durante la sincronización automática."
        )

    finally:
        db.close()