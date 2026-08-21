from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from app.config.settings import settings
from app.providers.biwenger import (
    create_biwenger_client,
)


BIWENGER_CDN_BASE_URL = (
    "https://cdn.biwenger.com/"
)

OUTPUT_FILE = Path(
    "biwenger_images_inspection.json"
)


def get_data_container(
    response: dict[str, Any],
) -> dict[str, Any]:
    data = response.get("data")

    if isinstance(data, dict):
        return data

    return response


def normalize_image_url(
    value: Any,
) -> str | None:
    """
    Convierte una ruta relativa de Biwenger en una URL completa.

    Ejemplo:

    i/p/hero/24576.png

    se transforma en:

    https://cdn.biwenger.com/i/p/hero/24576.png
    """
    if not isinstance(
        value,
        str,
    ):
        return None

    normalized = value.strip()

    if not normalized:
        return None

    if normalized.startswith(
        (
            "http://",
            "https://",
        )
    ):
        return normalized

    return urljoin(
        BIWENGER_CDN_BASE_URL,
        normalized.lstrip("/"),
    )


def safe_integer(
    value: Any,
) -> int | None:
    if isinstance(
        value,
        bool,
    ):
        return None

    if isinstance(
        value,
        int,
    ):
        return value

    if isinstance(
        value,
        str,
    ):
        try:
            return int(value)
        except ValueError:
            return None

    return None


def extract_players(
    competition_data: dict[str, Any],
) -> list[dict[str, Any]]:
    container = get_data_container(
        competition_data
    )

    raw_players = container.get(
        "players"
    )

    if not isinstance(
        raw_players,
        dict,
    ):
        return []

    players: list[
        dict[str, Any]
    ] = []

    for raw_key, raw_player in (
        raw_players.items()
    ):
        if not isinstance(
            raw_player,
            dict,
        ):
            continue

        player_id = (
            safe_integer(
                raw_player.get("id")
            )
            or safe_integer(raw_key)
        )

        if player_id is None:
            continue

        icon_hero_path = (
            raw_player.get(
                "iconHero"
            )
        )

        photo_url = (
            normalize_image_url(
                icon_hero_path
            )
        )

        players.append(
            {
                "player_id": player_id,
                "name": raw_player.get(
                    "name"
                ),
                "slug": raw_player.get(
                    "slug"
                ),
                "team_id": safe_integer(
                    raw_player.get(
                        "teamID"
                    )
                ),
                "position_id": (
                    safe_integer(
                        raw_player.get(
                            "position"
                        )
                    )
                ),
                "status": raw_player.get(
                    "status"
                ),
                "fitness": raw_player.get(
                    "fitness",
                    [],
                ),
                "icon_hero_path": (
                    icon_hero_path
                    if isinstance(
                        icon_hero_path,
                        str,
                    )
                    else None
                ),
                "photo_url": photo_url,
                "has_photo": (
                    photo_url is not None
                ),
            }
        )

    players.sort(
        key=lambda player: (
            str(
                player.get("name")
                or ""
            ).lower(),
            int(
                player["player_id"]
            ),
        )
    )

    return players


def extract_teams(
    competition_data: dict[str, Any],
) -> list[dict[str, Any]]:
    container = get_data_container(
        competition_data
    )

    raw_teams = container.get(
        "teams"
    )

    if not isinstance(
        raw_teams,
        dict,
    ):
        return []

    teams: list[
        dict[str, Any]
    ] = []

    for raw_key, raw_team in (
        raw_teams.items()
    ):
        if not isinstance(
            raw_team,
            dict,
        ):
            continue

        team_id = (
            safe_integer(
                raw_team.get("id")
            )
            or safe_integer(raw_key)
        )

        if team_id is None:
            continue

        image_fields = {
            key: value
            for key, value
            in raw_team.items()
            if any(
                fragment
                in key.lower()
                for fragment in (
                    "logo",
                    "icon",
                    "image",
                    "photo",
                    "crest",
                    "shield",
                )
            )
        }

        teams.append(
            {
                "team_id": team_id,
                "name": raw_team.get(
                    "name"
                ),
                "slug": raw_team.get(
                    "slug"
                ),
                "logo_url": None,
                "image_fields_found": (
                    image_fields
                ),
            }
        )

    teams.sort(
        key=lambda team: (
            str(
                team.get("name")
                or ""
            ).lower(),
            int(
                team["team_id"]
            ),
        )
    )

    return teams


def extract_user_icon(
    user_data: dict[str, Any],
) -> dict[str, Any]:
    container = get_data_container(
        user_data
    )

    icon_path = container.get(
        "icon"
    )

    return {
        "user_id": safe_integer(
            container.get("id")
        ),
        "user_name": container.get(
            "name"
        ),
        "icon_path": (
            icon_path
            if isinstance(
                icon_path,
                str,
            )
            else None
        ),
        "icon_url": (
            normalize_image_url(
                icon_path
            )
        ),
    }


def build_report(
    *,
    user_data: dict[str, Any],
    competition_data: dict[str, Any],
) -> dict[str, Any]:
    players = extract_players(
        competition_data
    )

    teams = extract_teams(
        competition_data
    )

    players_with_photo = [
        player
        for player in players
        if player["has_photo"]
    ]

    players_without_photo = [
        player
        for player in players
        if not player["has_photo"]
    ]

    teams_with_image_field = [
        team
        for team in teams
        if team[
            "image_fields_found"
        ]
    ]

    return {
        "summary": {
            "players_total": len(
                players
            ),
            "players_with_photo": len(
                players_with_photo
            ),
            "players_without_photo": (
                len(
                    players_without_photo
                )
            ),
            "teams_total": len(
                teams
            ),
            "teams_with_image_field": (
                len(
                    teams_with_image_field
                )
            ),
            "teams_without_image_field": (
                len(teams)
                - len(
                    teams_with_image_field
                )
            ),
        },
        "user": extract_user_icon(
            user_data
        ),
        "players": players,
        "teams": teams,
    }


def print_summary(
    report: dict[str, Any],
) -> None:
    summary = report[
        "summary"
    ]

    print("=" * 72)
    print(
        "RESUMEN DE IMÁGENES DE BIWENGER"
    )
    print("=" * 72)

    print(
        "Jugadores encontrados:",
        summary["players_total"],
    )

    print(
        "Jugadores con foto:",
        summary[
            "players_with_photo"
        ],
    )

    print(
        "Jugadores sin foto:",
        summary[
            "players_without_photo"
        ],
    )

    print(
        "Equipos encontrados:",
        summary["teams_total"],
    )

    print(
        "Equipos con campo de imagen:",
        summary[
            "teams_with_image_field"
        ],
    )

    print(
        "Equipos sin campo de imagen:",
        summary[
            "teams_without_image_field"
        ],
    )

    print()
    print("=" * 72)
    print(
        "PRIMERAS FOTOS DE JUGADORES"
    )
    print("=" * 72)

    shown = 0

    for player in report[
        "players"
    ]:
        if not player[
            "has_photo"
        ]:
            continue

        print(
            f"{player['player_id']} | "
            f"{player['name']} | "
            f"{player['photo_url']}"
        )

        shown += 1

        if shown >= 20:
            break

    print()
    print("=" * 72)
    print(
        "EQUIPOS"
    )
    print("=" * 72)

    for team in report[
        "teams"
    ]:
        print(
            f"{team['team_id']} | "
            f"{team['name']} | "
            f"slug={team['slug']} | "
            f"logo={team['logo_url']}"
        )

    print()
    print(
        "Archivo JSON guardado en:"
    )
    print(
        OUTPUT_FILE.resolve()
    )


def main() -> None:
    user_id = (
        settings.BIWENGER_USER_ID
    )

    league_id = (
        settings.BIWENGER_LEAGUE_ID
    )

    if user_id is None:
        raise RuntimeError(
            "Falta BIWENGER_USER_ID "
            "en backend/.env."
        )

    if league_id is None:
        raise RuntimeError(
            "Falta BIWENGER_LEAGUE_ID "
            "en backend/.env."
        )

    with create_biwenger_client() as client:
        client.login()

        user_data = (
            client.get_user_data(
                user_id=user_id,
                league_id=league_id,
            )
        )

        competition_data = (
            client.get_competition_data(
                competition="la-liga",
                language="es",
                score_id=5,
            )
        )

    report = build_report(
        user_data=user_data,
        competition_data=(
            competition_data
        ),
    )

    OUTPUT_FILE.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print_summary(
        report
    )


if __name__ == "__main__":
    main()