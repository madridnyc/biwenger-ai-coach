from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from typing import Any

from app.config.settings import settings
from app.providers.biwenger import (
    BiwengerClient,
    BiwengerConnectionError,
)


def find_first_collection(
    data: Any,
    possible_keys: set[str],
) -> list[Any] | dict[str, Any]:
    if isinstance(data, Mapping):
        for key, value in data.items():
            if (
                str(key).lower() in possible_keys
                and isinstance(value, (list, dict))
            ):
                return value

        for value in data.values():
            result = find_first_collection(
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
            result = find_first_collection(
                item,
                possible_keys,
            )

            if result:
                return result

    return []


def collection_size(
    value: list[Any] | dict[str, Any],
) -> int:
    return len(value)


def first_items(
    value: list[Any] | dict[str, Any],
    limit: int = 10,
) -> list[Any]:
    if isinstance(value, list):
        return value[:limit]

    return list(value.values())[:limit]


def get_name(
    item: Any,
) -> str:
    if not isinstance(item, Mapping):
        return "Sin nombre"

    return str(
        item.get("name")
        or item.get("fullName")
        or item.get("full_name")
        or item.get("title")
        or "Sin nombre"
    )


def get_id(
    item: Any,
) -> Any:
    if not isinstance(item, Mapping):
        return None

    return (
        item.get("id")
        or item.get("playerID")
        or item.get("playerId")
        or item.get("teamID")
        or item.get("teamId")
    )


def main() -> int:
    print("=" * 60)
    print("Biwenger AI Coach - Catálogo real de competición")
    print("=" * 60)
    print("Modo: exclusivamente lectura")
    print()

    try:
        with BiwengerClient(
            email=settings.BIWENGER_EMAIL or "",
            password=settings.BIWENGER_PASSWORD or "",
        ) as client:
            print("Consultando catálogo de LaLiga...")

            response = client.get_competition_data(
                competition="la-liga",
                language="es",
                score_id=5,
            )

        data = response.get("data", response)

        players = find_first_collection(
            data,
            {
                "players",
            },
        )

        teams = find_first_collection(
            data,
            {
                "teams",
                "clubs",
            },
        )

        print("✓ Catálogo recibido")
        print(
            f"Jugadores detectados: "
            f"{collection_size(players)}"
        )
        print(
            f"Equipos detectados: "
            f"{collection_size(teams)}"
        )
        print()

        if players:
            print("Primeros jugadores:")

            for index, player in enumerate(
                first_items(players),
                start=1,
            ):
                print(
                    f"  {index}. "
                    f"{get_name(player)} "
                    f"(ID: {get_id(player)})"
                )

            print()

        print("=" * 60)
        print("CATÁLOGO REAL VALIDADO")
        print("No se ha modificado ningún dato.")
        print("=" * 60)

        return 0

    except BiwengerConnectionError as exc:
        print()
        print("ERROR DE CONEXIÓN")
        print(str(exc))

        return 1

    except Exception as exc:
        print()
        print("ERROR INESPERADO")
        print(f"{type(exc).__name__}: {exc}")

        return 2


if __name__ == "__main__":
    sys.exit(main())