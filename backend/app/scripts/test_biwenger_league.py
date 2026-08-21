from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from typing import Any

from app.config.settings import settings
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerClient,
    BiwengerConnectionError,
)


SENSITIVE_KEYS = {
    "token",
    "access_token",
    "refresh_token",
    "password",
    "email",
    "authorization",
}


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


def safe_keys(
    value: Any,
) -> list[str]:
    if not isinstance(value, Mapping):
        return []

    return sorted(
        str(key)
        for key in value.keys()
        if str(key).lower() not in SENSITIVE_KEYS
    )


def find_first_list(
    data: Any,
    possible_keys: set[str],
) -> list[Any]:
    if isinstance(data, Mapping):
        for key, value in data.items():
            if (
                str(key).lower() in possible_keys
                and isinstance(value, list)
            ):
                return value

        for value in data.values():
            result = find_first_list(
                value,
                possible_keys,
            )

            if result:
                return result

    elif isinstance(data, Sequence) and not isinstance(
        data,
        (str, bytes, bytearray),
    ):
        for item in data:
            result = find_first_list(
                item,
                possible_keys,
            )

            if result:
                return result

    return []


def find_first_mapping(
    data: Any,
    possible_keys: set[str],
) -> dict[str, Any] | None:
    if isinstance(data, Mapping):
        for key, value in data.items():
            if (
                str(key).lower() in possible_keys
                and isinstance(value, Mapping)
            ):
                return dict(value)

        for value in data.values():
            result = find_first_mapping(
                value,
                possible_keys,
            )

            if result is not None:
                return result

    elif isinstance(data, Sequence) and not isinstance(
        data,
        (str, bytes, bytearray),
    ):
        for item in data:
            result = find_first_mapping(
                item,
                possible_keys,
            )

            if result is not None:
                return result

    return None


def get_display_name(
    item: Mapping[str, Any],
) -> str:
    return str(
        item.get("name")
        or item.get("username")
        or item.get("teamName")
        or item.get("team_name")
        or item.get("title")
        or "Sin nombre"
    )


def get_identifier(
    item: Mapping[str, Any],
) -> Any:
    return (
        item.get("id")
        or item.get("userID")
        or item.get("userId")
        or item.get("user_id")
    )


def main() -> int:
    print("=" * 60)
    print("Biwenger AI Coach - Diagnóstico de liga real")
    print("=" * 60)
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

            print(
                f"Consultando usuario {user_id} "
                f"en liga {league_id}..."
            )

            response = client.get_user_data(
                user_id=user_id,
                league_id=league_id,
            )

        print("✓ Datos reales recibidos")
        print()

        data = response.get("data", response)

        if not isinstance(data, Mapping):
            raise RuntimeError(
                "La respuesta no contiene un objeto "
                "de datos reconocible."
            )

        league = find_first_mapping(
            data,
            {
                "league",
            },
        )

        account = find_first_mapping(
            data,
            {
                "account",
                "user",
            },
        )

        players = find_first_list(
            data,
            {
                "players",
                "squad",
            },
        )

        market = find_first_list(
            data,
            {
                "market",
                "marketplayers",
                "market_players",
            },
        )

        members = find_first_list(
            data,
            {
                "members",
                "users",
                "participants",
                "standings",
                "ranking",
            },
        )

        if league is not None:
            print(
                "Liga detectada: "
                f"{get_display_name(league)} "
                f"(ID: {get_identifier(league)})"
            )
        else:
            print(
                "Liga detectada: no se ha podido "
                "extraer automáticamente."
            )

        if account is not None:
            print(
                "Cuenta detectada: "
                f"{get_display_name(account)} "
                f"(ID: {get_identifier(account)})"
            )

        print(f"Jugadores de plantilla detectados: {len(players)}")
        print(f"Entradas de mercado detectadas: {len(market)}")
        print(f"Miembros o posiciones detectados: {len(members)}")
        print()

        if players:
            print("Primeros jugadores de la plantilla:")

            for index, player in enumerate(
                players[:10],
                start=1,
            ):
                if isinstance(player, Mapping):
                    print(
                        f"  {index}. "
                        f"{get_display_name(player)} "
                        f"(ID: {get_identifier(player)})"
                    )
                else:
                    print(f"  {index}. {player}")

            print()

        if members:
            print("Primeros miembros o posiciones:")

            for index, member in enumerate(
                members[:10],
                start=1,
            ):
                if isinstance(member, Mapping):
                    print(
                        f"  {index}. "
                        f"{get_display_name(member)} "
                        f"(ID: {get_identifier(member)})"
                    )
                else:
                    print(f"  {index}. {member}")

            print()

        print(
            "Claves principales de data: "
            + ", ".join(safe_keys(data))
        )

        print()
        print("=" * 60)
        print("LECTURA DE LA LIGA VALIDADA")
        print("No se ha realizado ninguna operación de escritura.")
        print("=" * 60)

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
        print("ERROR DE CONFIGURACIÓN O FORMATO")
        print(str(exc))

        return 3

    except Exception as exc:
        print()
        print("ERROR INESPERADO")
        print(f"{type(exc).__name__}: {exc}")

        return 4


if __name__ == "__main__":
    sys.exit(main())