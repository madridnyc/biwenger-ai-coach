from __future__ import annotations

from pprint import pprint

from app.config.settings import settings
from app.providers.biwenger import BiwengerClient


def main() -> None:
    with BiwengerClient(
        email=settings.BIWENGER_EMAIL or "",
        password=settings.BIWENGER_PASSWORD or "",
    ) as client:
        response = client.get_competition_data(
            competition="la-liga",
            language="es",
            score_id=5,
        )

    data = response.get("data", response)
    players = data.get("players", {})

    player = (
        players.get("1780")
        or players.get(1780)
    )

    print("JUGADOR ID 1780")
    print("-" * 60)
    pprint(player)


if __name__ == "__main__":
    main()