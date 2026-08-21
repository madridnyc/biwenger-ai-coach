from __future__ import annotations

from app.models.player import Player
from app.models.squad_player import SquadPlayer
from app.schemas.lineup_selection import (
    PlayerStatusBadge,
)


class PlayerVisualStatusService:
    DOUBTFUL_STATUSES = {
        "doubt",
        "doubtful",
        "questionable",
        "duda",
    }

    SUSPENDED_STATUSES = {
        "suspended",
        "suspension",
        "sanctioned",
        "sancionado",
    }

    UNAVAILABLE_STATUSES = {
        "unavailable",
        "not_available",
        "out",
        "not_called",
        "no_convocado",
    }

    @classmethod
    def build_badges(
        cls,
        *,
        player: Player,
        squad_entry: SquadPlayer,
        recommended_starter: bool,
    ) -> list[PlayerStatusBadge]:
        badges: list[PlayerStatusBadge] = []

        normalized_status = (
            player.status.strip().lower()
            if player.status
            else "ok"
        )

        if player.injured:
            badges.append(
                PlayerStatusBadge(
                    code="injured",
                    label="Lesionado",
                    level="danger",
                    tooltip=(
                        player.status_info
                        or "El jugador figura como lesionado."
                    ),
                )
            )

        elif normalized_status in cls.DOUBTFUL_STATUSES:
            badges.append(
                PlayerStatusBadge(
                    code="doubtful",
                    label="Duda",
                    level="warning",
                    tooltip=(
                        player.status_info
                        or "Su disponibilidad no está confirmada."
                    ),
                )
            )

        elif normalized_status in cls.SUSPENDED_STATUSES:
            badges.append(
                PlayerStatusBadge(
                    code="suspended",
                    label="Sancionado",
                    level="danger",
                    tooltip=(
                        player.status_info
                        or "El jugador figura como sancionado."
                    ),
                )
            )

        elif normalized_status in cls.UNAVAILABLE_STATUSES:
            badges.append(
                PlayerStatusBadge(
                    code="unavailable",
                    label="No disponible",
                    level="danger",
                    tooltip=(
                        player.status_info
                        or "El jugador no está disponible."
                    ),
                )
            )

        elif recommended_starter:
            badges.append(
                PlayerStatusBadge(
                    code="recommended_starter",
                    label="Titular recomendado",
                    level="positive",
                    tooltip=(
                        "Forma parte del once recomendado "
                        "por el AI Coach."
                    ),
                )
            )

        if squad_entry.is_captain:
            badges.append(
                PlayerStatusBadge(
                    code="captain",
                    label="Capitán",
                    level="info",
                    tooltip=(
                        "Está marcado como capitán "
                        "en la plantilla."
                    ),
                )
            )

        if player.price_increment > 0:
            badges.append(
                PlayerStatusBadge(
                    code="rising_value",
                    label="Valor en subida",
                    level="positive",
                    tooltip=(
                        "Su valor de mercado ha subido "
                        f"{player.price_increment:,} €."
                    ),
                )
            )

        elif player.price_increment < 0:
            badges.append(
                PlayerStatusBadge(
                    code="falling_value",
                    label="Valor en bajada",
                    level="warning",
                    tooltip=(
                        "Su valor de mercado ha bajado "
                        f"{abs(player.price_increment):,} €."
                    ),
                )
            )

        return badges

    @classmethod
    def get_availability_status(
        cls,
        *,
        player: Player,
        recommended_starter: bool,
    ) -> str:
        normalized_status = (
            player.status.strip().lower()
            if player.status
            else "ok"
        )

        if player.injured:
            return "injured"

        if normalized_status in cls.DOUBTFUL_STATUSES:
            return "doubtful"

        if normalized_status in cls.SUSPENDED_STATUSES:
            return "suspended"

        if normalized_status in cls.UNAVAILABLE_STATUSES:
            return "unavailable"

        if recommended_starter:
            return "recommended_starter"

        return "available"