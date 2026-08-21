from __future__ import annotations

from collections import Counter
from typing import Any

from app.config.settings import settings
from app.providers.biwenger import (
    create_biwenger_client,
)


def get_data_container(
    response: dict[str, Any],
) -> dict[str, Any]:
    data = response.get("data")

    if isinstance(data, dict):
        return data

    return response


def get_board_events(
    response: dict[str, Any],
) -> list[dict[str, Any]]:
    data = get_data_container(
        response
    )

    league = data.get("league")

    if not isinstance(
        league,
        dict,
    ):
        return []

    board = league.get(
        "board"
    )

    if not isinstance(
        board,
        list,
    ):
        return []

    return [
        event
        for event in board
        if isinstance(
            event,
            dict,
        )
    ]


def main() -> None:
    user_id = int(
        settings.BIWENGER_USER_ID
    )

    league_id = int(
        settings.BIWENGER_LEAGUE_ID
    )

    with create_biwenger_client() as client:
        client.login()

        response = client.get_home_data(
            user_id=user_id,
            league_id=league_id,
        )

    events = get_board_events(
        response
    )

    event_type_counts = Counter(
        str(
            event.get(
                "type",
                "unknown",
            )
        )
        for event in events
    )

    completed_operations = 0
    market_operations = 0
    auction_operations = 0
    winning_bids = 0
    losing_bids = 0

    involved_users: set[int] = set()

    for event in events:
        event_type = event.get(
            "type"
        )

        content = event.get(
            "content"
        )

        if not isinstance(
            content,
            list,
        ):
            continue

        for item in content:
            if not isinstance(
                item,
                dict,
            ):
                continue

            from_user = item.get(
                "from"
            )

            to_user = item.get(
                "to"
            )

            if isinstance(
                from_user,
                dict,
            ):
                from_user_id = (
                    from_user.get(
                        "id"
                    )
                )

                if isinstance(
                    from_user_id,
                    int,
                ):
                    involved_users.add(
                        from_user_id
                    )

            if isinstance(
                to_user,
                dict,
            ):
                to_user_id = (
                    to_user.get(
                        "id"
                    )
                )

                if isinstance(
                    to_user_id,
                    int,
                ):
                    involved_users.add(
                        to_user_id
                    )

            bids = item.get(
                "bids"
            )

            if isinstance(
                bids,
                list,
            ):
                losing_bids += len(
                    bids
                )

                for bid in bids:
                    if not isinstance(
                        bid,
                        dict,
                    ):
                        continue

                    bid_user = bid.get(
                        "user"
                    )

                    if not isinstance(
                        bid_user,
                        dict,
                    ):
                        continue

                    bid_user_id = (
                        bid_user.get(
                            "id"
                        )
                    )

                    if isinstance(
                        bid_user_id,
                        int,
                    ):
                        involved_users.add(
                            bid_user_id
                        )

            if event_type == "market":
                market_operations += 1

                if isinstance(
                    to_user,
                    dict,
                ):
                    winning_bids += 1

            elif event_type == "transfer":
                completed_operations += 1

                if (
                    item.get("type")
                    == "auction"
                ):
                    auction_operations += 1

                    if isinstance(
                        to_user,
                        dict,
                    ):
                        winning_bids += 1

    print(
        "=" * 72
    )
    print(
        "RESUMEN DE ACTIVIDAD DE LA LIGA"
    )
    print(
        "=" * 72
    )

    print(
        "Eventos encontrados:",
        len(events),
    )

    print(
        "Tipos de evento:"
    )

    for (
        event_type,
        count,
    ) in sorted(
        event_type_counts.items()
    ):
        print(
            f"  - {event_type}: {count}"
        )

    print()
    print(
        "Operaciones completadas:",
        completed_operations,
    )
    print(
        "Compras de mercado:",
        market_operations,
    )
    print(
        "Operaciones de subasta:",
        auction_operations,
    )
    print(
        "Pujas ganadoras detectadas:",
        winning_bids,
    )
    print(
        "Pujas competidoras detectadas:",
        losing_bids,
    )
    print(
        "Usuarios implicados:",
        len(involved_users),
    )

    print()
    print(
        "IDs de usuarios implicados:"
    )

    for user_id in sorted(
        involved_users
    ):
        print(
            f"  - {user_id}"
        )


if __name__ == "__main__":
    main()