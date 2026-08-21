from __future__ import annotations

from collections.abc import Mapping, Sequence
from getpass import getpass
from pprint import pprint
from typing import Any

from app.config.settings import settings
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerClient,
    BiwengerConnectionError,
)


MAX_TEAMS_TO_INSPECT = 5
MAX_GAMES_PER_TEAM = 3

SENSITIVE_TERMS = {
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "password",
    "cookie",
    "cookies",
    "session",
    "email",
}


def main() -> None:
    print("=" * 72)
    print("Biwenger AI Coach - Inspector de próximos partidos")
    print("=" * 72)
    print("Modo: exclusivamente lectura")
    print("No se mostrarán credenciales, tokens ni cookies.")
    print()

    email = _get_setting_text(
        "BIWENGER_EMAIL",
    )

    password = _get_setting_text(
        "BIWENGER_PASSWORD",
    )

    if not email:
        email = input(
            "Correo de Biwenger: "
        ).strip()

    if not password:
        password = getpass(
            "Contraseña de Biwenger: "
        )

    user_id = _read_positive_integer(
        label="USER_ID de Biwenger",
        default=_get_setting_integer(
            "BIWENGER_USER_ID",
        ),
    )

    league_id = _read_positive_integer(
        label="LEAGUE_ID de Biwenger",
        default=_get_setting_integer(
            "BIWENGER_LEAGUE_ID",
        ),
    )

    competition = _read_text(
        label="Slug de competición",
        default=(
            _get_setting_text(
                "BIWENGER_COMPETITION",
            )
            or "la-liga"
        ),
    )

    score_id = _read_positive_integer(
        label="Score ID",
        default=(
            _get_setting_integer(
                "BIWENGER_SCORE_ID",
            )
            or 5
        ),
    )

    try:
        with BiwengerClient(
            email=email,
            password=password,
        ) as client:
            print()
            print("Iniciando sesión...")

            client.login()

            print("✓ Login correcto")
            print("Descargando datos de competición...")

            competition_response = (
                client.get_competition_data(
                    competition=competition,
                    language="es",
                    score_id=score_id,
                )
            )

            print("✓ Datos de competición descargados")

            print()
            print("Descargando datos básicos del usuario...")

            user_response = client.get_user_data(
                user_id=user_id,
                league_id=league_id,
            )

            print("✓ Datos de usuario descargados")

        competition_data = _get_data_object(
            competition_response
        )

        user_data = _get_data_object(
            user_response
        )

        teams = _get_mapping(
            competition_data,
            "teams",
        )

        print()
        print("=" * 72)
        print("INFORMACIÓN GENERAL")
        print("=" * 72)

        print(
            f"Equipos encontrados: {len(teams)}"
        )

        _print_possible_current_round(
            competition_data=competition_data,
            user_data=user_data,
        )

        print()
        print("=" * 72)
        print("ESTRUCTURA REAL DE NEXTGAMES")
        print("=" * 72)

        if not teams:
            print(
                "No se encontró la colección data.teams "
                "en la respuesta de Biwenger."
            )
            return

        inspected_teams = 0

        for raw_team_id, raw_team in teams.items():
            if not isinstance(
                raw_team,
                Mapping,
            ):
                continue

            team = dict(raw_team)

            raw_next_games = team.get(
                "nextGames"
            )

            if not _is_sequence(
                raw_next_games
            ):
                continue

            next_games = list(
                raw_next_games
            )

            if not next_games:
                continue

            team_name = _first_text(
                team,
                keys=(
                    "name",
                    "shortName",
                    "slug",
                ),
                default=f"Equipo {raw_team_id}",
            )

            print()
            print("-" * 72)
            print(
                f"EQUIPO {raw_team_id}: {team_name}"
            )
            print("-" * 72)

            print(
                "Claves disponibles en el equipo:"
            )

            print(
                sorted(
                    str(key)
                    for key in team.keys()
                    if not _is_sensitive_key(
                        str(key)
                    )
                )
            )

            print()
            print(
                "Número de próximos partidos: "
                f"{len(next_games)}"
            )

            for game_index, raw_game in enumerate(
                next_games[
                    :MAX_GAMES_PER_TEAM
                ]
            ):
                print()
                print(
                    f"NEXTGAME [{game_index}]"
                )
                print("-" * 40)

                sanitized_game = _sanitize_value(
                    raw_game,
                    maximum_depth=8,
                )

                pprint(
                    sanitized_game,
                    width=120,
                    sort_dicts=True,
                )

                print()
                print(
                    "Claves detectadas en este partido:"
                )

                if isinstance(
                    raw_game,
                    Mapping,
                ):
                    print(
                        sorted(
                            str(key)
                            for key in raw_game.keys()
                            if not _is_sensitive_key(
                                str(key)
                            )
                        )
                    )

                else:
                    print(
                        f"Tipo inesperado: "
                        f"{type(raw_game).__name__}"
                    )

            inspected_teams += 1

            if (
                inspected_teams
                >= MAX_TEAMS_TO_INSPECT
            ):
                break

        if inspected_teams == 0:
            print(
                "No se encontraron equipos con "
                "elementos dentro de nextGames."
            )

        print()
        print("=" * 72)
        print("RESUMEN DE CAMPOS NEXTGAMES")
        print("=" * 72)

        field_summary = _collect_next_game_fields(
            teams
        )

        if not field_summary:
            print(
                "No se pudieron recopilar campos "
                "de próximos partidos."
            )

        else:
            for field_path, occurrences in sorted(
                field_summary.items(),
                key=lambda item: item[0].lower(),
            ):
                print(
                    f"- {field_path}: "
                    f"{occurrences} aparición(es)"
                )

        print()
        print("=" * 72)
        print("INSPECCIÓN FINALIZADA")
        print("=" * 72)
        print(
            "No se ha modificado ningún dato en Biwenger."
        )

    except BiwengerAuthenticationError as exc:
        print()
        print("ERROR DE AUTENTICACIÓN")
        print(str(exc))

    except BiwengerConnectionError as exc:
        print()
        print("ERROR DE CONEXIÓN")
        print(str(exc))

    except KeyboardInterrupt:
        print()
        print(
            "Inspección cancelada por el usuario."
        )

    except Exception as exc:
        print()
        print("ERROR INESPERADO")
        print(
            f"{type(exc).__name__}: {exc}"
        )


def _get_data_object(
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    data = payload.get(
        "data"
    )

    if isinstance(
        data,
        Mapping,
    ):
        return dict(data)

    return dict(payload)


def _get_mapping(
    payload: Mapping[str, Any],
    key: str,
) -> dict[str, Any]:
    value = payload.get(
        key
    )

    if not isinstance(
        value,
        Mapping,
    ):
        return {}

    return {
        str(item_key): item_value
        for item_key, item_value in value.items()
    }


def _print_possible_current_round(
    *,
    competition_data: Mapping[str, Any],
    user_data: Mapping[str, Any],
) -> None:
    possible_paths = [
        (
            "competition_data.round",
            competition_data.get("round"),
        ),
        (
            "competition_data.currentRound",
            competition_data.get(
                "currentRound"
            ),
        ),
        (
            "competition_data.matchday",
            competition_data.get(
                "matchday"
            ),
        ),
        (
            "competition_data.currentMatchday",
            competition_data.get(
                "currentMatchday"
            ),
        ),
        (
            "user_data.round",
            user_data.get("round"),
        ),
        (
            "user_data.currentRound",
            user_data.get(
                "currentRound"
            ),
        ),
        (
            "user_data.matchday",
            user_data.get(
                "matchday"
            ),
        ),
        (
            "user_data.currentMatchday",
            user_data.get(
                "currentMatchday"
            ),
        ),
    ]

    found = False

    print()
    print(
        "Posibles campos directos de jornada:"
    )

    for path, value in possible_paths:
        if value is None:
            continue

        found = True

        print(
            f"- {path}: "
            f"{_safe_preview(value)}"
        )

    if not found:
        print(
            "- No se encontraron campos directos "
            "de jornada en el nivel superior."
        )


def _collect_next_game_fields(
    teams: Mapping[str, Any],
) -> dict[str, int]:
    field_summary: dict[str, int] = {}

    for raw_team in teams.values():
        if not isinstance(
            raw_team,
            Mapping,
        ):
            continue

        next_games = raw_team.get(
            "nextGames"
        )

        if not _is_sequence(
            next_games
        ):
            continue

        for raw_game in next_games:
            _collect_field_paths(
                value=raw_game,
                current_path="nextGames[]",
                field_summary=field_summary,
                current_depth=0,
                maximum_depth=8,
            )

    return field_summary


def _collect_field_paths(
    *,
    value: Any,
    current_path: str,
    field_summary: dict[str, int],
    current_depth: int,
    maximum_depth: int,
) -> None:
    if current_depth > maximum_depth:
        return

    if isinstance(
        value,
        Mapping,
    ):
        for raw_key, child_value in value.items():
            key = str(raw_key)

            if _is_sensitive_key(key):
                continue

            child_path = (
                f"{current_path}.{key}"
            )

            field_summary[child_path] = (
                field_summary.get(
                    child_path,
                    0,
                )
                + 1
            )

            _collect_field_paths(
                value=child_value,
                current_path=child_path,
                field_summary=field_summary,
                current_depth=current_depth + 1,
                maximum_depth=maximum_depth,
            )

        return

    if _is_sequence(value):
        for child_value in value:
            _collect_field_paths(
                value=child_value,
                current_path=(
                    f"{current_path}[]"
                ),
                field_summary=field_summary,
                current_depth=current_depth + 1,
                maximum_depth=maximum_depth,
            )


def _sanitize_value(
    value: Any,
    *,
    maximum_depth: int,
    current_depth: int = 0,
) -> Any:
    if current_depth > maximum_depth:
        return "<profundidad máxima>"

    if isinstance(
        value,
        Mapping,
    ):
        sanitized: dict[str, Any] = {}

        for raw_key, child_value in value.items():
            key = str(raw_key)

            if _is_sensitive_key(key):
                continue

            sanitized[key] = _sanitize_value(
                child_value,
                maximum_depth=maximum_depth,
                current_depth=current_depth + 1,
            )

        return sanitized

    if _is_sequence(value):
        return [
            _sanitize_value(
                child_value,
                maximum_depth=maximum_depth,
                current_depth=current_depth + 1,
            )
            for child_value in list(value)[:20]
        ]

    if isinstance(
        value,
        (
            str,
            int,
            float,
            bool,
        ),
    ) or value is None:
        return value

    return str(value)


def _safe_preview(
    value: Any,
) -> str:
    sanitized = _sanitize_value(
        value,
        maximum_depth=3,
    )

    text = str(
        sanitized
    ).strip()

    if len(text) > 250:
        return (
            text[:247]
            + "..."
        )

    return text


def _first_text(
    payload: Mapping[str, Any],
    *,
    keys: tuple[str, ...],
    default: str,
) -> str:
    for key in keys:
        value = payload.get(
            key
        )

        if value is None:
            continue

        text = str(
            value
        ).strip()

        if text:
            return text

    return default


def _is_sequence(
    value: Any,
) -> bool:
    return (
        isinstance(
            value,
            Sequence,
        )
        and not isinstance(
            value,
            (
                str,
                bytes,
                bytearray,
            ),
        )
    )


def _normalize_key(
    value: str,
) -> str:
    return "".join(
        character.lower()
        for character in value
        if character.isalnum()
    )


def _is_sensitive_key(
    key: str,
) -> bool:
    normalized_key = _normalize_key(
        key
    )

    return any(
        sensitive_term
        in normalized_key
        for sensitive_term
        in SENSITIVE_TERMS
    )


def _get_setting_text(
    name: str,
) -> str:
    value = getattr(
        settings,
        name,
        None,
    )

    if value is None:
        return ""

    return str(
        value
    ).strip()


def _get_setting_integer(
    name: str,
) -> int | None:
    value = getattr(
        settings,
        name,
        None,
    )

    if value is None:
        return None

    try:
        parsed_value = int(
            value
        )

    except (
        TypeError,
        ValueError,
    ):
        return None

    if parsed_value <= 0:
        return None

    return parsed_value


def _read_positive_integer(
    *,
    label: str,
    default: int | None,
) -> int:
    while True:
        suffix = (
            f" [{default}]"
            if default is not None
            else ""
        )

        raw_value = input(
            f"{label}{suffix}: "
        ).strip()

        if (
            not raw_value
            and default is not None
        ):
            return default

        try:
            parsed_value = int(
                raw_value
            )

        except ValueError:
            print(
                "Introduce un número entero válido."
            )
            continue

        if parsed_value <= 0:
            print(
                "El valor debe ser mayor que cero."
            )
            continue

        return parsed_value


def _read_text(
    *,
    label: str,
    default: str,
) -> str:
    while True:
        raw_value = input(
            f"{label} [{default}]: "
        ).strip()

        result = (
            raw_value
            or default
        )

        if result:
            return result

        print(
            "El valor no puede estar vacío."
        )


if __name__ == "__main__":
    main()