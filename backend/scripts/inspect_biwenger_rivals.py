from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config.settings import settings
from app.providers.biwenger import (
    BiwengerClient,
)


OUTPUT_FILE = Path(
    "biwenger_rivals_structure.json"
)

INTERESTING_TERMS = {
    "user",
    "users",
    "member",
    "members",
    "participant",
    "participants",
    "ranking",
    "standings",
    "classification",
    "league",
    "players",
    "squad",
    "balance",
    "points",
}


def print_structure(
    value: Any,
    *,
    path: str = "root",
    depth: int = 0,
    maximum_depth: int = 8,
) -> None:
    if depth > maximum_depth:
        return

    indentation = "  " * depth

    if isinstance(value, dict):
        print(
            f"{indentation}{path}: "
            f"object ({len(value)} keys)"
        )

        for key, child in value.items():
            print_structure(
                child,
                path=f"{path}.{key}",
                depth=depth + 1,
                maximum_depth=maximum_depth,
            )

        return

    if isinstance(value, list):
        print(
            f"{indentation}{path}: "
            f"list ({len(value)} items)"
        )

        if value:
            print_structure(
                value[0],
                path=f"{path}[0]",
                depth=depth + 1,
                maximum_depth=maximum_depth,
            )

        return

    print(
        f"{indentation}{path}: "
        f"{type(value).__name__}"
    )


def find_interesting_paths(
    value: Any,
    *,
    path: str = "root",
) -> list[
    tuple[str, Any]
]:
    matches: list[
        tuple[str, Any]
    ] = []

    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"

            normalized_key = (
                str(key)
                .strip()
                .lower()
            )

            if any(
                term in normalized_key
                for term in INTERESTING_TERMS
            ):
                matches.append(
                    (
                        child_path,
                        child,
                    )
                )

            matches.extend(
                find_interesting_paths(
                    child,
                    path=child_path,
                )
            )

    elif isinstance(value, list):
        for index, child in enumerate(
            value[:5]
        ):
            matches.extend(
                find_interesting_paths(
                    child,
                    path=f"{path}[{index}]",
                )
            )

    return matches


def describe_value(
    value: Any,
) -> str:
    if isinstance(value, dict):
        return (
            f"dict "
            f"({len(value)} keys: "
            f"{list(value.keys())[:12]})"
        )

    if isinstance(value, list):
        return (
            f"list "
            f"({len(value)} items)"
        )

    return (
        f"{type(value).__name__}: "
        f"{value!r}"
    )


def main() -> None:
    if not settings.BIWENGER_EMAIL:
        raise RuntimeError(
            "Falta BIWENGER_EMAIL."
        )

    if not settings.BIWENGER_PASSWORD:
        raise RuntimeError(
            "Falta BIWENGER_PASSWORD."
        )

    if not settings.BIWENGER_USER_ID:
        raise RuntimeError(
            "Falta BIWENGER_USER_ID."
        )

    if not settings.BIWENGER_LEAGUE_ID:
        raise RuntimeError(
            "Falta BIWENGER_LEAGUE_ID."
        )

    client = BiwengerClient(
        email=settings.BIWENGER_EMAIL,
        password=settings.BIWENGER_PASSWORD,
    )

    try:
        client.login()

        data = client.get_user_data(
            user_id=(
                settings.BIWENGER_USER_ID
            ),
            league_id=(
                settings.BIWENGER_LEAGUE_ID
            ),
            fields=(
                "*,"
                "account(id,name),"
                "league(*),"
                "players(*),"
                "market,"
                "offers,"
                "seasons,"
                "lastPositions"
            ),
        )

    finally:
        client.close()

    OUTPUT_FILE.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("=" * 90)
    print("ESTRUCTURA GENERAL")
    print("=" * 90)

    print_structure(
        data,
        maximum_depth=7,
    )

    matches = find_interesting_paths(
        data
    )

    print()
    print("=" * 90)
    print("RUTAS RELACIONADAS CON RIVALES")
    print("=" * 90)

    unique_paths: set[str] = set()

    for path, value in matches:
        if path in unique_paths:
            continue

        unique_paths.add(path)

        print(
            f"{path} | "
            f"{describe_value(value)}"
        )

    print()
    print(
        "La respuesta completa se ha "
        f"guardado en: {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()