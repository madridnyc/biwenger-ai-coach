from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session, joinedload

from app.models.league_member import LeagueMember
from app.models.player import Player
from app.models.squad_player import SquadPlayer
from app.providers.biwenger.client import (
    BiwengerAuthenticationError,
    BiwengerClient,
    BiwengerConnectionError,
)
from app.schemas.biwenger_lineup import (
    BiwengerCurrentLineupResponse,
    BiwengerLineupPlayer,
    BiwengerLineupPreviewResponse,
    BiwengerLineupRequest,
    BiwengerLineupSaveResponse,
)


class BiwengerLineupService:
    def preview(
        self,
        *,
        db: Session,
        request: BiwengerLineupRequest,
    ) -> BiwengerLineupPreviewResponse:
        player_map = self._load_and_validate_players(
            db=db,
            request=request,
        )

        starters = [
            self._to_schema(player_map[player_id])
            for player_id in request.starter_player_ids
        ]

        reserves = [
            (
                self._to_schema(player_map[player_id])
                if player_id is not None
                else None
            )
            for player_id in request.reserve_player_ids
        ]

        captain = (
            self._to_schema(
                player_map[request.captain_player_id]
            )
            if request.captain_player_id is not None
            else None
        )

        striker = (
            self._to_schema(
                player_map[request.striker_player_id]
            )
            if request.striker_player_id is not None
            else None
        )

        return BiwengerLineupPreviewResponse(
            league_member_id=request.league_member_id,
            formation=request.formation,
            starters=starters,
            reserves=reserves,
            captain=captain,
            striker=striker,
        )

    def get_current(
        self,
        *,
        db: Session,
        league_member_id: int,
        context: dict[str, Any],
    ) -> BiwengerCurrentLineupResponse:
        user_id, league_id = self._validate_context(
            db=db,
            league_member_id=league_member_id,
            context=context,
        )

        with BiwengerClient(
            email=context["email"],
            password=context["password"],
        ) as client:
            client.login()
            response = client.get_current_lineup(
                user_id=user_id,
                league_id=league_id,
            )

        lineup = self._extract_lineup(response)

        starter_external_ids = self._integer_list(
            lineup.get("playersID")
            or lineup.get("playersId")
            or lineup.get("players")
        )

        reserve_external_ids = self._nullable_integer_list(
            lineup.get("reservesID")
            or lineup.get("reservesId")
            or lineup.get("reserves")
        )

        captain_external_id = self._optional_int(
            lineup.get("captain")
        )

        striker_external_id = self._optional_int(
            lineup.get("striker")
        )

        external_ids = {
            *starter_external_ids,
            *[
                player_id
                for player_id in reserve_external_ids
                if player_id is not None
            ],
        }

        if captain_external_id is not None:
            external_ids.add(captain_external_id)

        if striker_external_id is not None:
            external_ids.add(striker_external_id)

        players_by_external_id = self._players_by_biwenger_id(
            db=db,
            external_ids=external_ids,
        )

        return BiwengerCurrentLineupResponse(
            formation=self._optional_string(
                lineup.get("type")
                or lineup.get("formation")
            ),
            starter_biwenger_ids=starter_external_ids,
            reserve_biwenger_ids=reserve_external_ids,
            captain_biwenger_id=captain_external_id,
            striker_biwenger_id=striker_external_id,
            starter_player_ids=[
                players_by_external_id[player_id].id
                for player_id in starter_external_ids
                if player_id in players_by_external_id
            ],
            reserve_player_ids=[
                (
                    players_by_external_id[player_id].id
                    if (
                        player_id is not None
                        and player_id in players_by_external_id
                    )
                    else None
                )
                for player_id in reserve_external_ids
            ],
            captain_player_id=(
                players_by_external_id[captain_external_id].id
                if (
                    captain_external_id is not None
                    and captain_external_id
                    in players_by_external_id
                )
                else None
            ),
            striker_player_id=(
                players_by_external_id[striker_external_id].id
                if (
                    striker_external_id is not None
                    and striker_external_id
                    in players_by_external_id
                )
                else None
            ),
            raw_lineup=lineup,
        )

    def save(
        self,
        *,
        db: Session,
        request: BiwengerLineupRequest,
        context: dict[str, Any],
    ) -> BiwengerLineupSaveResponse:
        player_map = self._load_and_validate_players(
            db=db,
            request=request,
        )

        user_id, league_id = self._validate_context(
            db=db,
            league_member_id=request.league_member_id,
            context=context,
        )

        starter_external_ids = [
            self._require_external_id(
                player_map[player_id]
            )
            for player_id in request.starter_player_ids
        ]

        reserve_external_ids = [
            (
                self._require_external_id(
                    player_map[player_id]
                )
                if player_id is not None
                else None
            )
            for player_id in request.reserve_player_ids
        ]

        captain_external_id = (
            self._require_external_id(
                player_map[request.captain_player_id]
            )
            if request.captain_player_id is not None
            else None
        )

        striker_external_id = (
            self._require_external_id(
                player_map[request.striker_player_id]
            )
            if request.striker_player_id is not None
            else None
        )

        with BiwengerClient(
            email=context["email"],
            password=context["password"],
        ) as client:
            client.login()

            biwenger_response = client.save_lineup(
                user_id=user_id,
                league_id=league_id,
                formation=request.formation,
                player_ids=starter_external_ids,
                reserve_ids=reserve_external_ids,
                captain_id=captain_external_id,
                striker_id=striker_external_id,
            )

            current_response = client.get_current_lineup(
                user_id=user_id,
                league_id=league_id,
            )

        current_lineup = self._build_current_response(
            db=db,
            response=current_response,
        )

        verified = self._is_verified(
            request=request,
            current=current_lineup,
        )

        return BiwengerLineupSaveResponse(
            success=True,
            verified=verified,
            message=(
                "Alineación guardada y verificada en Biwenger."
                if verified
                else (
                    "Biwenger respondió correctamente, pero la "
                    "verificación posterior no coincide por completo."
                )
            ),
            biwenger_response=biwenger_response,
            current_lineup=current_lineup,
        )

    def _build_current_response(
        self,
        *,
        db: Session,
        response: dict[str, Any],
    ) -> BiwengerCurrentLineupResponse:
        lineup = self._extract_lineup(response)

        starter_external_ids = self._integer_list(
            lineup.get("playersID")
            or lineup.get("playersId")
            or lineup.get("players")
        )

        reserve_external_ids = self._nullable_integer_list(
            lineup.get("reservesID")
            or lineup.get("reservesId")
            or lineup.get("reserves")
        )

        captain_external_id = self._optional_int(
            lineup.get("captain")
        )

        striker_external_id = self._optional_int(
            lineup.get("striker")
        )

        external_ids = {
            *starter_external_ids,
            *[
                player_id
                for player_id in reserve_external_ids
                if player_id is not None
            ],
        }

        players_by_external_id = self._players_by_biwenger_id(
            db=db,
            external_ids=external_ids,
        )

        return BiwengerCurrentLineupResponse(
            formation=self._optional_string(
                lineup.get("type")
                or lineup.get("formation")
            ),
            starter_biwenger_ids=starter_external_ids,
            reserve_biwenger_ids=reserve_external_ids,
            captain_biwenger_id=captain_external_id,
            striker_biwenger_id=striker_external_id,
            starter_player_ids=[
                players_by_external_id[player_id].id
                for player_id in starter_external_ids
                if player_id in players_by_external_id
            ],
            reserve_player_ids=[
                (
                    players_by_external_id[player_id].id
                    if (
                        player_id is not None
                        and player_id in players_by_external_id
                    )
                    else None
                )
                for player_id in reserve_external_ids
            ],
            captain_player_id=(
                players_by_external_id[captain_external_id].id
                if (
                    captain_external_id is not None
                    and captain_external_id
                    in players_by_external_id
                )
                else None
            ),
            striker_player_id=(
                players_by_external_id[striker_external_id].id
                if (
                    striker_external_id is not None
                    and striker_external_id
                    in players_by_external_id
                )
                else None
            ),
            raw_lineup=lineup,
        )

    def _load_and_validate_players(
        self,
        *,
        db: Session,
        request: BiwengerLineupRequest,
    ) -> dict[int, Player]:
        requested_ids = {
            *request.starter_player_ids,
            *[
                player_id
                for player_id in request.reserve_player_ids
                if player_id is not None
            ],
        }

        if request.captain_player_id is not None:
            requested_ids.add(request.captain_player_id)

        if request.striker_player_id is not None:
            requested_ids.add(request.striker_player_id)

        squad_entries = (
            db.query(SquadPlayer)
            .options(
                joinedload(SquadPlayer.player)
            )
            .filter(
                SquadPlayer.league_member_id
                == request.league_member_id,
                SquadPlayer.player_id.in_(requested_ids),
            )
            .all()
        )

        players_by_id = {
            entry.player_id: entry.player
            for entry in squad_entries
        }

        missing_ids = sorted(
            requested_ids.difference(players_by_id)
        )

        if missing_ids:
            raise ValueError(
                "Los siguientes jugadores no pertenecen a la "
                f"plantilla indicada: {missing_ids}"
            )

        players_without_biwenger_id = [
            player.name
            for player in players_by_id.values()
            if player.biwenger_id is None
        ]

        if players_without_biwenger_id:
            raise ValueError(
                "Hay jugadores sin ID de Biwenger sincronizado: "
                + ", ".join(
                    sorted(players_without_biwenger_id)
                )
            )

        return players_by_id

    @staticmethod
    def _to_schema(
        player: Player,
    ) -> BiwengerLineupPlayer:
        if player.biwenger_id is None:
            raise ValueError(
                f"{player.name} no tiene biwenger_id."
            )

        return BiwengerLineupPlayer(
            player_id=player.id,
            biwenger_id=player.biwenger_id,
            player_name=player.name,
        )

    @staticmethod
    def _require_external_id(
        player: Player,
    ) -> int:
        if player.biwenger_id is None:
            raise ValueError(
                f"{player.name} no tiene biwenger_id."
            )

        return player.biwenger_id

    @staticmethod
    def _validate_context(
        *,
        db: Session,
        league_member_id: int,
        context: dict[str, Any],
    ) -> tuple[int, int]:
        league_member = db.get(LeagueMember, league_member_id)
        if league_member is None or league_member.league is None:
            raise ValueError("Miembro de liga no encontrado.")

        user_id = int(context["user_id"])
        league_id = int(context["league_id"])
        if league_member.external_id != user_id:
            raise ValueError(
                "La membresía no corresponde a la cuenta de Biwenger conectada."
            )
        if league_member.league.external_id != league_id:
            raise ValueError(
                "La liga no corresponde a la cuenta de Biwenger conectada."
            )
        return user_id, league_id

    @staticmethod
    def _extract_lineup(
        response: dict[str, Any],
    ) -> dict[str, Any]:
        direct_lineup = response.get("lineup")

        if isinstance(direct_lineup, dict):
            return direct_lineup

        data = response.get("data")

        if isinstance(data, dict):
            data_lineup = data.get("lineup")

            if isinstance(data_lineup, dict):
                return data_lineup

            user = data.get("user")

            if isinstance(user, dict):
                user_lineup = user.get("lineup")

                if isinstance(user_lineup, dict):
                    return user_lineup

        user = response.get("user")

        if isinstance(user, dict):
            user_lineup = user.get("lineup")

            if isinstance(user_lineup, dict):
                return user_lineup

        raise BiwengerConnectionError(
            "Biwenger no devolvió una alineación reconocible."
        )

    @staticmethod
    def _integer_list(
        value: Any,
    ) -> list[int]:
        if not isinstance(value, list):
            return []

        result: list[int] = []

        for item in value:
            parsed = BiwengerLineupService._optional_int(item)

            if parsed is not None:
                result.append(parsed)

        return result

    @staticmethod
    def _nullable_integer_list(
        value: Any,
    ) -> list[int | None]:
        if not isinstance(value, list):
            return []

        return [
            BiwengerLineupService._optional_int(item)
            for item in value
        ]

    @staticmethod
    def _optional_int(
        value: Any,
    ) -> int | None:
        """
        Convierte a entero los IDs devueltos por Biwenger.

        Algunos campos, como ``captain`` y ``striker``, llegan
        como objetos con la forma ``{"id": 12345}``, mientras
        que ``playersID`` y ``reservesID`` contienen enteros.
        """
        if value is None or isinstance(value, bool):
            return None

        if isinstance(value, dict):
            value = (
                value.get("id")
                or value.get("playerID")
                or value.get("playerId")
                or value.get("player_id")
            )

        if value is None or isinstance(value, bool):
            return None

        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return None

        return parsed if parsed > 0 else None

    @staticmethod
    def _optional_string(
        value: Any,
    ) -> str | None:
        if value is None:
            return None

        parsed = str(value).strip()
        return parsed or None

    @staticmethod
    def _players_by_biwenger_id(
        *,
        db: Session,
        external_ids: set[int],
    ) -> dict[int, Player]:
        if not external_ids:
            return {}

        players = (
            db.query(Player)
            .filter(
                Player.biwenger_id.in_(external_ids)
            )
            .all()
        )

        return {
            player.biwenger_id: player
            for player in players
            if player.biwenger_id is not None
        }

    @staticmethod
    def _is_verified(
        *,
        request: BiwengerLineupRequest,
        current: BiwengerCurrentLineupResponse,
    ) -> bool:
        expected_reserves = list(
            request.reserve_player_ids
        )

        current_reserves = list(
            current.reserve_player_ids
        )

        while (
            expected_reserves
            and expected_reserves[-1] is None
        ):
            expected_reserves.pop()

        while (
            current_reserves
            and current_reserves[-1] is None
        ):
            current_reserves.pop()

        return (
            current.formation == request.formation
            and current.starter_player_ids
            == request.starter_player_ids
            and current_reserves == expected_reserves
            and current.captain_player_id
            == request.captain_player_id
            and current.striker_player_id
            == request.striker_player_id
        )


__all__ = [
    "BiwengerAuthenticationError",
    "BiwengerConnectionError",
    "BiwengerLineupService",
]
