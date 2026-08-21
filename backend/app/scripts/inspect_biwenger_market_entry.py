from __future__ import annotations

from pprint import pprint

from app.config.settings import settings
from app.providers.biwenger import BiwengerClient


def main() -> None:
    user_id = settings.BIWENGER_USER_ID
    league_id = settings.BIWENGER_LEAGUE_ID

    if user_id is None or league_id is None:
        raise RuntimeError(
            "Faltan BIWENGER_USER_ID o BIWENGER_LEAGUE_ID."
        )

    with BiwengerClient(
        email=settings.BIWENGER_EMAIL or "",
        password=settings.BIWENGER_PASSWORD or "",
    ) as client:
        client.login()

        user_response = client.get_user_data(
            user_id=user_id,
            league_id=league_id,
        )

        competition_response = client.get_competition_data(
            competition="la-liga",
            language="es",
            score_id=5,
        )

    user_data = user_response.get(
        "data",
        user_response,
    )

    competition_data = competition_response.get(
        "data",
        competition_response,
    )

    market = user_data.get("market", [])
    players = competition_data.get("players", {})

    print("PRIMERA ENTRADA DEL MERCADO")
    print("-" * 60)

    if market:
        pprint(market[0])
    else:
        print("No hay entradas de mercado.")

    print()
    print("JUGADOR CORRESPONDIENTE EN EL CATÁLOGO")
    print("-" * 60)

    if market:
        entry = market[0]

        player_id = (
            entry.get("playerID")
            or entry.get("playerId")
            or entry.get("player_id")
            or entry.get("id")
        )

        if player_id is not None:
            player = (
                players.get(str(player_id))
                or players.get(player_id)
            )

            pprint(player)
        else:
            print("No se pudo detectar el ID del jugador.")


if __name__ == "__main__":
    main()