from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.database.database import SessionLocal
from app.models.league_member import LeagueMember
from app.models.squad_player import SquadPlayer


def read_model_columns(
    model: type[Any],
) -> list[str]:
    mapper = inspect(model)

    return [
        column.key
        for column in mapper.columns
    ]


def read_value(
    instance: Any,
    attribute_name: str,
    default: Any = None,
) -> Any:
    return getattr(
        instance,
        attribute_name,
        default,
    )


def format_money(
    value: Any,
) -> str:
    try:
        parsed_value = int(value)
    except (
        TypeError,
        ValueError,
    ):
        return "No disponible"

    return (
        f"{parsed_value:,}"
        .replace(",", ".")
        + " €"
    )


def inspect_members(
    db: Session,
) -> None:
    member_columns = read_model_columns(
        LeagueMember
    )

    squad_player_columns = read_model_columns(
        SquadPlayer
    )

    print("=" * 90)
    print("COLUMNAS DE LEAGUE_MEMBER")
    print("=" * 90)

    for column_name in member_columns:
        print(f"- {column_name}")

    print()
    print("=" * 90)
    print("COLUMNAS DE SQUAD_PLAYER")
    print("=" * 90)

    for column_name in squad_player_columns:
        print(f"- {column_name}")

    members = (
        db.query(LeagueMember)
        .order_by(
            LeagueMember.id.asc(),
        )
        .all()
    )

    squad_players = (
        db.query(SquadPlayer)
        .order_by(
            SquadPlayer.league_member_id.asc(),
            SquadPlayer.id.asc(),
        )
        .all()
    )

    squad_by_member: dict[
        int,
        list[SquadPlayer],
    ] = defaultdict(list)

    for squad_player in squad_players:
        squad_by_member[
            squad_player.league_member_id
        ].append(
            squad_player
        )

    print()
    print("=" * 90)
    print("RESUMEN DE MIEMBROS DE LIGA")
    print("=" * 90)

    print(
        f"Miembros encontrados: {len(members)}"
    )

    print(
        f"Jugadores de plantilla encontrados: "
        f"{len(squad_players)}"
    )

    if not members:
        print()
        print(
            "No hay miembros de liga guardados."
        )
        return

    for member in members:
        member_squad = squad_by_member.get(
            member.id,
            [],
        )

        member_name = (
            read_value(
                member,
                "name",
            )
            or read_value(
                member,
                "team_name",
            )
            or read_value(
                member,
                "user_name",
            )
            or f"Miembro #{member.id}"
        )

        balance = read_value(
            member,
            "balance",
        )

        external_id = (
            read_value(
                member,
                "external_id",
            )
            or read_value(
                member,
                "user_id",
            )
        )

        is_current_user = bool(
            read_value(
                member,
                "is_current_user",
                False,
            )
        )

        total_squad_value = 0
        players_with_price = 0

        position_counts: dict[str, int] = (
            defaultdict(int)
        )

        player_names: list[str] = []

        for squad_player in member_squad:
            player = read_value(
                squad_player,
                "player",
            )

            if player is None:
                continue

            player_name = (
                read_value(
                    player,
                    "name",
                )
                or f"Jugador #{squad_player.player_id}"
            )

            player_names.append(
                str(player_name)
            )

            position = (
                read_value(
                    player,
                    "position",
                )
                or "unknown"
            )

            position_counts[
                str(position)
            ] += 1

            price = (
                read_value(
                    squad_player,
                    "purchase_price",
                )
                or read_value(
                    squad_player,
                    "price",
                )
                or read_value(
                    player,
                    "price",
                )
                or read_value(
                    player,
                    "market_value",
                )
            )

            try:
                total_squad_value += int(
                    price
                )
                players_with_price += 1
            except (
                TypeError,
                ValueError,
            ):
                pass

        print()
        print("-" * 90)
        print(
            f"ID interno: {member.id}"
        )
        print(
            f"ID externo: {external_id}"
        )
        print(
            f"Nombre: {member_name}"
        )
        print(
            f"Liga: {member.league_id}"
        )
        print(
            f"Saldo: {format_money(balance)}"
        )
        print(
            f"Usuario actual: {is_current_user}"
        )
        print(
            f"Jugadores: {len(member_squad)}"
        )
        print(
            "Valor estimado de plantilla: "
            f"{format_money(total_squad_value)}"
        )
        print(
            "Jugadores con precio disponible: "
            f"{players_with_price}"
        )
        print(
            "Distribución por posición: "
            f"{dict(position_counts)}"
        )

        if player_names:
            print(
                "Primeros jugadores: "
                + ", ".join(
                    player_names[:8]
                )
            )
        else:
            print(
                "Primeros jugadores: "
                "sin datos"
            )

    members_without_squad = [
        member
        for member in members
        if not squad_by_member.get(
            member.id
        )
    ]

    print()
    print("=" * 90)
    print("DIAGNÓSTICO")
    print("=" * 90)

    if len(members) <= 1:
        print(
            "Solo existe un miembro de liga. "
            "La sincronización todavía no guarda "
            "a los rivales."
        )
    else:
        print(
            "Hay varios miembros de liga guardados."
        )

    if members_without_squad:
        print(
            "Miembros sin plantilla: "
            + ", ".join(
                str(member.id)
                for member in members_without_squad
            )
        )
    else:
        print(
            "Todos los miembros tienen jugadores "
            "de plantilla asociados."
        )


def main() -> None:
    db = SessionLocal()

    try:
        inspect_members(
            db
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()