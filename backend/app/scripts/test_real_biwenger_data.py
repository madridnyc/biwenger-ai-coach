from __future__ import annotations

import sys

from app.config.settings import settings
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerClient,
    BiwengerConnectionError,
)
from app.services.biwenger import (
    RealBiwengerDataService,
)


def validate_settings() -> None:
    missing: list[str] = []

    if not settings.BIWENGER_EMAIL:
        missing.append("BIWENGER_EMAIL")

    if not settings.BIWENGER_PASSWORD:
        missing.append("BIWENGER_PASSWORD")

    if settings.BIWENGER_USER_ID is None:
        missing.append("BIWENGER_USER_ID")

    if settings.BIWENGER_LEAGUE_ID is None:
        missing.append("BIWENGER_LEAGUE_ID")

    if missing:
        raise RuntimeError(
            "Faltan variables en backend/.env: "
            + ", ".join(missing)
        )


def main() -> int:
    print("=" * 64)
    print("Biwenger AI Coach - Datos reales enriquecidos")
    print("=" * 64)
    print("Modo: exclusivamente lectura")
    print()

    try:
        validate_settings()

        user_id = settings.BIWENGER_USER_ID
        league_id = settings.BIWENGER_LEAGUE_ID

        assert user_id is not None
        assert league_id is not None

        with BiwengerClient(
            email=settings.BIWENGER_EMAIL or "",
            password=settings.BIWENGER_PASSWORD or "",
        ) as client:
            print("Iniciando sesión...")
            client.login()
            print("✓ Login correcto")

            service = RealBiwengerDataService(
                client
            )

            print("Descargando datos reales...")

            result = service.get_real_data(
                user_id=user_id,
                league_id=league_id,
                competition="la-liga",
                score_id=5,
            )

        print("✓ Datos combinados correctamente")
        print()
        print(f"Liga: {result.league_name}")
        print(f"Usuario: {result.user_name}")
        print(f"Saldo: {result.balance:,} €")
        print(f"Plantilla: {result.squad_count} jugadores")
        print(f"Mercado: {result.market_count} jugadores")
        print()

        print("PLANTILLA REAL")
        print("-" * 64)

        for index, player in enumerate(
            result.squad,
            start=1,
        ):
            print(
                f"{index:>2}. "
                f"{player.name} | "
                f"{player.position} | "
                f"{player.team_name or 'Sin equipo'} | "
                f"{player.price:,} € | "
                f"{player.points} puntos"
            )

        print()
        print("MERCADO REAL")
        print("-" * 64)

        for index, player in enumerate(
            result.market,
            start=1,
        ):
            displayed_price = (
                player.asking_price
                if player.asking_price is not None
                else player.price
            )

            print(
                f"{index:>2}. "
                f"{player.name} | "
                f"{player.position} | "
                f"{player.team_name or 'Sin equipo'} | "
                f"{displayed_price:,} €"
            )

        print()
        print("=" * 64)
        print("LECTURA REAL ENRIQUECIDA VALIDADA")
        print("No se ha modificado ningún dato de Biwenger.")
        print("=" * 64)

        return 0

    except BiwengerAuthenticationError as exc:
        print()
        print("ERROR DE AUTENTICACIÓN")
        print(str(exc))

        return 1

    except BiwengerConnectionError as exc:
        print()
        print("ERROR DE CONEXIÓN")
        print(str(exc))

        return 2

    except RuntimeError as exc:
        print()
        print("ERROR DE CONFIGURACIÓN")
        print(str(exc))

        return 3

    except Exception as exc:
        print()
        print("ERROR INESPERADO")
        print(f"{type(exc).__name__}: {exc}")

        return 4


if __name__ == "__main__":
    sys.exit(main())