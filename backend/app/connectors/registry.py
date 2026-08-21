from dataclasses import dataclass

from app.config.settings import settings


@dataclass(frozen=True)
class ConnectorDefinition:
    provider: str
    display_name: str
    mode: str
    operational: bool
    configured: bool
    message: str


class ConnectorRegistry:
    """Single source of truth for current and future external connectors."""

    @staticmethod
    def definitions() -> list[ConnectorDefinition]:
        openai_configured = bool(settings.OPENAI_API_KEY)
        telegram_configured = bool(settings.TELEGRAM_BOT_TOKEN)
        laliga_configured = bool(
            settings.LALIGA_FANTASY_CLIENT_ID
            and settings.LALIGA_FANTASY_CLIENT_SECRET
            and settings.LALIGA_FANTASY_REDIRECT_URI
        )

        return [
            ConnectorDefinition(
                provider="biwenger",
                display_name="Biwenger",
                mode="user",
                operational=True,
                configured=True,
                message=(
                    "Conexión por usuario disponible para lectura, "
                    "sincronización y guardado de alineaciones."
                ),
            ),
            ConnectorDefinition(
                provider="openai",
                display_name="OpenAI",
                mode="platform",
                operational=False,
                configured=openai_configured,
                message=(
                    "Preparado; se activará al configurar OPENAI_API_KEY."
                ),
            ),
            ConnectorDefinition(
                provider="telegram",
                display_name="Telegram",
                mode="platform",
                operational=False,
                configured=telegram_configured,
                message=(
                    "Preparado; se activará al configurar TELEGRAM_BOT_TOKEN."
                ),
            ),
            ConnectorDefinition(
                provider="laliga_fantasy",
                display_name="LALIGA Fantasy",
                mode="oauth",
                operational=False,
                configured=laliga_configured,
                message=(
                    "Adaptador OAuth preparado; pendiente de credenciales "
                    "oficiales de LALIGA Fantasy."
                ),
            ),
        ]
