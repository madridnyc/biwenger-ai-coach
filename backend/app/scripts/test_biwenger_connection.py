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


def find_first_value(
    data: Any,
    keys: set[str],
) -> Any | None:
    if isinstance(data, Mapping):
        for key, value in data.items():
            if str(key).lower() in keys:
                return value

        for value in data.values():
            result = find_first_value(value, keys)

            if result is not None:
                return result

    elif isinstance(data, Sequence) and not isinstance(
        data,
        (str, bytes, bytearray),
    ):
        for item in data:
            result = find_first_value(item, keys)

            if result is not None:
                return result

    return None


def find_first_list(
    data: Any,
    keys: set[str],
) -> list[Any]:
    if isinstance(data, Mapping):
        for key, value in data.items():
            if (
                str(key).lower() in keys
                and isinstance(value, list)
            ):
                return value

        for value in data.values():
            result = find_first_list(value, keys)

            if result:
                return result

    elif isinstance(data, Sequence) and not isinstance(
        data,
        (str, bytes, bytearray),
    ):
        for item in data:
            result = find_first_list(item, keys)

            if result:
                return result

    return []


def safe_top_level_keys(
    data: dict[str, Any],
) -> list[str]:
    return sorted(
        key
        for key in data.keys()
        if key.lower() not in SENSITIVE_KEYS
    )


def validate_settings() -> None:
    missing: list[str] = []

    if not settings.BIWENGER_EMAIL:
        missing.append("BIWENGER_EMAIL")

    if not settings.BIWENGER_PASSWORD:
        missing.append("BIWENGER_PASSWORD")

    if missing:
        variables = ", ".join(missing)

        raise RuntimeError(
            f"Faltan variables en backend/.env: {variables}"
        )


def main() -> int:
    print("=" * 52)
    print("Biwenger AI Coach - Prueba de conexión")
    print("=" * 52)
    print("Modo: solo lectura")
    print()

    try:
        validate_settings()

        with BiwengerClient(
            email=settings.BIWENGER_EMAIL or "",
            password=settings.BIWENGER_PASSWORD or "",
        ) as client:
            print("Conectando con Biwenger...")

            client.login()

            print("✓ Login correcto")
            print("✓ Token recibido en memoria")
            print("Consultando la cuenta...")

            account = client.get_account()

        account_id = find_first_value(
            account,
            {
                "id",
                "userid",
                "user_id",
                "accountid",
                "account_id",
            },
        )

        account_name = find_first_value(
            account,
            {
                "name",
                "username",
                "displayname",
                "display_name",
                "nick",
                "nickname",
            },
        )

        leagues = find_first_list(
            account,
            {
                "leagues",
                "competitions",
                "accounts",
                "teams",
            },
        )

        print("✓ Cuenta obtenida")
        print()

        if account_name is not None:
            print(f"Usuario: {account_name}")

        if account_id is not None:
            print(f"ID detectado: {account_id}")

        print(f"Ligas o equipos detectados: {len(leagues)}")

        if leagues:
            print()
            print("Elementos encontrados:")

            for index, league in enumerate(
                leagues,
                start=1,
            ):
                if isinstance(league, Mapping):
                    league_id = (
                        league.get("id")
                        or league.get("leagueId")
                        or league.get("league_id")
                    )

                    league_name = (
                        league.get("name")
                        or league.get("title")
                        or league.get("teamName")
                        or league.get("team_name")
                        or "Sin nombre"
                    )

                    print(
                        f"  {index}. "
                        f"{league_name} "
                        f"(ID: {league_id})"
                    )
                else:
                    print(f"  {index}. {league}")

        print()
        print(
            "Claves principales recibidas: "
            + ", ".join(safe_top_level_keys(account))
        )

        print()
        print("=" * 52)
        print("CONEXIÓN REAL VALIDADA")
        print("No se ha modificado ningún dato de tu cuenta.")
        print("=" * 52)

        return 0

    except BiwengerAuthenticationError as exc:
        print()
        print("ERROR DE AUTENTICACIÓN")
        print(str(exc))
        print(
            "Comprueba el correo y la contraseña "
            "guardados en backend/.env."
        )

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