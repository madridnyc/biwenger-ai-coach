from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any

from app.config.settings import settings
from app.providers.biwenger import BiwengerClient


def describe(
    value: Any,
    *,
    path: str = "root",
    depth: int = 0,
    maximum_depth: int = 5,
) -> None:
    if depth > maximum_depth:
        return

    indentation = "  " * depth

    if isinstance(value, Mapping):
        print(
            f"{indentation}{path}: object "
            f"({len(value)} keys)"
        )

        for key, child in value.items():
            child_path = f"{path}.{key}"

            if isinstance(child, Mapping):
                describe(
                    child,
                    path=child_path,
                    depth=depth + 1,
                    maximum_depth=maximum_depth,
                )

            elif (
                isinstance(child, Sequence)
                and not isinstance(
                    child,
                    (str, bytes, bytearray),
                )
            ):
                print(
                    f"{indentation}  {child_path}: "
                    f"list ({len(child)} items)"
                )

                if child:
                    describe(
                        child[0],
                        path=f"{child_path}[0]",
                        depth=depth + 2,
                        maximum_depth=maximum_depth,
                    )

            else:
                value_type = type(child).__name__

                print(
                    f"{indentation}  {child_path}: "
                    f"{value_type}"
                )

        return

    if (
        isinstance(value, Sequence)
        and not isinstance(
            value,
            (str, bytes, bytearray),
        )
    ):
        print(
            f"{indentation}{path}: list "
            f"({len(value)} items)"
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

    if settings.BIWENGER_USER_ID is None:
        raise RuntimeError(
            "Falta BIWENGER_USER_ID."
        )

    if settings.BIWENGER_LEAGUE_ID is None:
        raise RuntimeError(
            "Falta BIWENGER_LEAGUE_ID."
        )

    with BiwengerClient(
        email=settings.BIWENGER_EMAIL,
        password=settings.BIWENGER_PASSWORD,
    ) as client:
        client.login()

        response = client.get_user_data(
    user_id=settings.BIWENGER_USER_ID,
    league_id=settings.BIWENGER_LEAGUE_ID,
    fields=BiwengerClient.DEFAULT_USER_FIELDS,
)

    print("=" * 80)
    print("ESTRUCTURA DE LA RESPUESTA")
    print("=" * 80)

    describe(
        response,
        maximum_depth=6,
    )

    print()
    print("=" * 80)
    print("CLAVES RELACIONADAS CON MERCADO")
    print("=" * 80)

    def find_market_keys(
        value: Any,
        *,
        path: str = "root",
    ) -> None:
        if isinstance(value, Mapping):
            for key, child in value.items():
                child_path = f"{path}.{key}"

                normalized_key = str(key).lower()

                if any(
                    term in normalized_key
                    for term in (
                        "market",
                        "offer",
                        "bid",
                        "transfer",
                    )
                ):
                    print(
                        child_path,
                        "| tipo=",
                        type(child).__name__,
                        "| longitud=",
                        (
                            len(child)
                            if hasattr(child, "__len__")
                            else "n/a"
                        ),
                    )

                find_market_keys(
                    child,
                    path=child_path,
                )

        elif (
            isinstance(value, Sequence)
            and not isinstance(
                value,
                (str, bytes, bytearray),
            )
        ):
            for index, child in enumerate(
                value[:10]
            ):
                find_market_keys(
                    child,
                    path=f"{path}[{index}]",
                )

    find_market_keys(response)

    output_path = (
        "biwenger_user_data_structure.json"
    )

    with open(
        output_path,
        "w",
        encoding="utf-8",
    ) as output_file:
        json.dump(
            response,
            output_file,
            ensure_ascii=False,
            indent=2,
        )

    print()
    print(
        "La respuesta completa se ha guardado en:"
    )
    print(output_path)


if __name__ == "__main__":
    main()