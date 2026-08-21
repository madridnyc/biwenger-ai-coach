from __future__ import annotations

import sys

import app.models as registered_models  # noqa: F401

from app.config.settings import settings
from app.database.database import SessionLocal
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerClient,
    BiwengerConnectionError,
)
from app.services.biwenger import (
    RealBiwengerDataService,
    RealBiwengerSyncService,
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


def ask_for_confirmation() -> bool:
    print()
    print(
        "La siguiente operación guardará estos datos "
        "en SQLite."
    )
    print(
        "No se modificará nada en tu cuenta de Biwenger."
    )
    print()

    answer = input(
        "Escribe SINCRONIZAR para continuar: "
    ).strip()

    return answer == "SINCRONIZAR"


def main() -> int:
    print("=" * 68)
    print("Biwenger AI Coach - Sincronización real")
    print("=" * 68)
    print("Biwenger: solo lectura")
    print("SQLite local: escritura controlada")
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
            print("Iniciando sesión en Biwenger...")
            client.login()
            print("✓ Login correcto")

            data_service = RealBiwengerDataService(
                client
            )

            print("Descargando datos reales...")

            real_data = data_service.get_real_data(
                user_id=user_id,
                league_id=league_id,
                competition="la-liga",
                score_id=5,
            )

        print("✓ Datos reales descargados")
        print()
        print(f"Liga: {real_data.league_name}")
        print(f"Usuario: {real_data.user_name}")
        print(f"Saldo: {real_data.balance:,} €")
        print(
            "Plantilla: "
            f"{real_data.squad_count} jugadores"
        )
        print(
            "Mercado: "
            f"{real_data.market_count} jugadores"
        )
        print(
            "Equipos: "
            f"{real_data.teams_count}"
        )
        print(
            "Partidos únicos: "
            f"{real_data.fixtures_count}"
        )
        print(
            "Jornada actual: "
            f"{real_data.current_matchday}"
        )

        print()
        print("Primeros jugadores de la plantilla:")

        for player in real_data.squad[:5]:
            print(
                f"  - {player.name} | "
                f"{player.position} | "
                f"{player.price:,} €"
            )

        print()
        print("Primeros jugadores del mercado:")

        for player in real_data.market[:5]:
            displayed_price = (
                player.asking_price
                if player.asking_price is not None
                else player.price
            )

            print(
                f"  - {player.name} | "
                f"{player.position} | "
                f"{displayed_price:,} €"
            )

        print()
        print("Primeros partidos detectados:")

        for fixture in real_data.fixtures[:5]:
            print(
                f"  - {fixture.fixture_id} | "
                f"{fixture.home.team_id} vs "
                f"{fixture.away.team_id} | "
                f"fecha={fixture.starts_at} | "
                f"estado={fixture.status} | "
                f"dificultad local="
                f"{fixture.home.difficulty.rating} | "
                f"dificultad visitante="
                f"{fixture.away.difficulty.rating}"
            )

        if not ask_for_confirmation():
            print()
            print("Sincronización cancelada.")
            print(
                "No se ha escrito ningún dato en SQLite."
            )

            return 0

        db = SessionLocal()

        try:
            sync_service = RealBiwengerSyncService()

            print()
            print("Guardando datos en SQLite...")

            result = sync_service.synchronize(
                db,
                real_data=real_data,
                email=settings.BIWENGER_EMAIL or "",
            )

        finally:
            db.close()

        print("✓ Sincronización completada")
        print()
        print("RESULTADO")
        print("-" * 68)

        print(
            "Competición creada: "
            f"{result.competition_created}"
        )
        print(
            "Liga creada: "
            f"{result.league_created}"
        )
        print(
            "Usuario creado: "
            f"{result.user_created}"
        )
        print(
            "Miembro de liga creado: "
            f"{result.league_member_created}"
        )

        print()
        print(
            "Equipos creados: "
            f"{result.teams_created}"
        )
        print(
            "Equipos actualizados: "
            f"{result.teams_updated}"
        )
        print(
            "Equipos guardados: "
            f"{result.teams_count}"
        )

        print()
        print(
            "Partidos creados: "
            f"{result.fixtures_created}"
        )
        print(
            "Partidos actualizados: "
            f"{result.fixtures_updated}"
        )
        print(
            "Partidos omitidos: "
            f"{result.fixtures_skipped}"
        )
        print(
            "Partidos guardados: "
            f"{result.fixtures_count}"
        )

        print()
        print(
            "Jugadores creados: "
            f"{result.players_created}"
        )
        print(
            "Jugadores actualizados: "
            f"{result.players_updated}"
        )

        print()
        print(
            "Jugadores añadidos a plantilla: "
            f"{result.squad_players_created}"
        )
        print(
            "Jugadores de plantilla actualizados: "
            f"{result.squad_players_updated}"
        )
        print(
            "Jugadores retirados de plantilla: "
            f"{result.squad_players_removed}"
        )

        print()
        print(
            "Entradas de mercado creadas: "
            f"{result.market_players_created}"
        )
        print(
            "Entradas de mercado actualizadas: "
            f"{result.market_players_updated}"
        )
        print(
            "Entradas de mercado expiradas: "
            f"{result.market_players_expired}"
        )

        print()
        print(
            "Snapshots creados: "
            f"{result.snapshots_created}"
        )
        print(
            "Saldo guardado: "
            f"{result.balance:,} €"
        )
        print(
            "Plantilla guardada: "
            f"{result.squad_count}"
        )
        print(
            "Mercado guardado: "
            f"{result.market_count}"
        )

        print()
        print("=" * 68)
        print("SINCRONIZACIÓN REAL VALIDADA")
        print(
            "No se ha modificado ningún dato "
            "en Biwenger."
        )
        print("=" * 68)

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
        print(
            "ERROR DE CONFIGURACIÓN "
            "O SINCRONIZACIÓN"
        )
        print(str(exc))

        return 3

    except Exception as exc:
        print()
        print("ERROR INESPERADO")
        print(
            f"{type(exc).__name__}: {exc}"
        )

        return 4


if __name__ == "__main__":
    sys.exit(main())