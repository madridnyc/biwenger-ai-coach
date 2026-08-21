from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.league_board_event import LeagueBoardEvent
from app.models.league_member import LeagueMember
from app.models.market_bid import MarketBid
from app.models.player import Player
from app.schemas.league_activity import (
    LeagueActivitySyncResponse,
)
from app.services.intelligence.rival_profile_builder import (
    RivalProfileBuilder,
)


class LeagueActivitySyncService:
    """
    Sincroniza el tablón de actividad reciente de una liga.

    Guarda cada operación de ``data.league.board`` como un
    LeagueBoardEvent y registra por separado las pujas ganadoras
    y competidoras.

    La sincronización es idempotente: ejecutar varias veces el
    servicio con la misma respuesta no duplica eventos ni pujas.
    """

    IGNORED_EVENT_TYPES = {
        "adminText",
    }

    def __init__(self) -> None:
        self.rival_profile_builder = (
            RivalProfileBuilder()
        )

    def synchronize(
        self,
        db: Session,
        *,
        league_member_id: int,
        home_data: dict[str, Any],
    ) -> LeagueActivitySyncResponse | None:
        current_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if current_member is None:
            return None

        league_id = current_member.league_id

        members_by_external_id = (
            self._get_members_by_external_id(
                db=db,
                league_id=league_id,
            )
        )

        players_by_external_id = (
            self._get_players_by_external_id(
                db=db,
            )
        )

        board = self._extract_board(
            home_data
        )

        events_created = 0
        events_existing = 0
        events_skipped = 0

        winning_bids_created = 0
        competing_bids_created = 0
        bids_existing = 0

        operations_received = 0

        unknown_players: set[int] = set()
        unknown_members: set[int] = set()

        try:
            for board_block in board:
                event_type = str(
                    board_block.get(
                        "type",
                        "unknown",
                    )
                )

                if (
                    event_type
                    in self.IGNORED_EVENT_TYPES
                ):
                    continue

                content = board_block.get(
                    "content"
                )

                if not isinstance(
                    content,
                    list,
                ):
                    events_skipped += 1
                    continue

                event_timestamp = (
                    self._safe_int(
                        board_block.get(
                            "date"
                        )
                    )
                )

                occurred_at = (
                    self._timestamp_to_datetime(
                        event_timestamp
                    )
                    or datetime.now(
                        timezone.utc
                    )
                )

                for item in content:
                    operations_received += 1

                    if not isinstance(
                        item,
                        dict,
                    ):
                        events_skipped += 1
                        continue

                    player_external_id = (
                        self._safe_int(
                            item.get(
                                "player"
                            )
                        )
                    )

                    player = (
                        players_by_external_id.get(
                            player_external_id
                        )
                        if (
                            player_external_id
                            is not None
                        )
                        else None
                    )

                    if (
                        player_external_id
                        is not None
                        and player is None
                    ):
                        unknown_players.add(
                            player_external_id
                        )

                    from_external_id = (
                        self._extract_user_id(
                            item.get(
                                "from"
                            )
                        )
                    )

                    to_external_id = (
                        self._extract_user_id(
                            item.get(
                                "to"
                            )
                        )
                    )

                    from_member = (
                        members_by_external_id.get(
                            from_external_id
                        )
                        if (
                            from_external_id
                            is not None
                        )
                        else None
                    )

                    to_member = (
                        members_by_external_id.get(
                            to_external_id
                        )
                        if (
                            to_external_id
                            is not None
                        )
                        else None
                    )

                    if (
                        from_external_id
                        is not None
                        and from_member is None
                    ):
                        unknown_members.add(
                            from_external_id
                        )

                    if (
                        to_external_id
                        is not None
                        and to_member is None
                    ):
                        unknown_members.add(
                            to_external_id
                        )

                    amount = (
                        self._safe_int(
                            item.get(
                                "amount"
                            )
                        )
                        or 0
                    )

                    operation_type = (
                        str(
                            item.get(
                                "type"
                            )
                        )
                        if item.get(
                            "type"
                        )
                        is not None
                        else None
                    )

                    fingerprint = (
                        self._build_fingerprint(
                            league_id=league_id,
                            event_type=event_type,
                            operation_type=(
                                operation_type
                            ),
                            event_timestamp=(
                                event_timestamp
                            ),
                            player_external_id=(
                                player_external_id
                            ),
                            from_external_id=(
                                from_external_id
                            ),
                            to_external_id=(
                                to_external_id
                            ),
                            amount=amount,
                            raw_item=item,
                        )
                    )

                    board_event = (
                        db.query(
                            LeagueBoardEvent
                        )
                        .filter(
                            LeagueBoardEvent
                            .fingerprint
                            == fingerprint
                        )
                        .first()
                    )

                    event_was_created = False

                    if board_event is None:
                        board_event = (
                            LeagueBoardEvent(
                                fingerprint=(
                                    fingerprint
                                ),
                                league_id=(
                                    league_id
                                ),
                                event_type=(
                                    event_type
                                ),
                                operation_type=(
                                    operation_type
                                ),
                                player_id=(
                                    player.id
                                    if player
                                    is not None
                                    else None
                                ),
                                from_member_id=(
                                    from_member.id
                                    if from_member
                                    is not None
                                    else None
                                ),
                                to_member_id=(
                                    to_member.id
                                    if to_member
                                    is not None
                                    else None
                                ),
                                amount=amount,
                                occurred_at=(
                                    occurred_at
                                ),
                                raw_payload=item,
                            )
                        )

                        db.add(
                            board_event
                        )
                        db.flush()

                        events_created += 1
                        event_was_created = True

                    else:
                        events_existing += 1

                    (
                        winning_created,
                        competing_created,
                        existing_bids,
                    ) = self._synchronize_bids(
                        db=db,
                        board_event=board_event,
                        league_id=league_id,
                        player=player,
                        item=item,
                        event_type=event_type,
                        to_member=to_member,
                        members_by_external_id=(
                            members_by_external_id
                        ),
                        unknown_members=(
                            unknown_members
                        ),
                    )

                    winning_bids_created += (
                        winning_created
                    )

                    competing_bids_created += (
                        competing_created
                    )

                    bids_existing += (
                        existing_bids
                    )

                    if (
                        not event_was_created
                        and not winning_created
                        and not competing_created
                    ):
                        continue

            db.commit()

        except Exception:
            db.rollback()
            raise

        profiles = (
            self.rival_profile_builder
            .build_for_league(
                db=db,
                league_id=league_id,
            )
        )

        return LeagueActivitySyncResponse(
            league_member_id=(
                current_member.id
            ),
            league_id=league_id,
            synchronized_at=datetime.now(
                timezone.utc
            ),
            board_blocks_received=len(
                board
            ),
            operations_received=(
                operations_received
            ),
            events_created=events_created,
            events_existing=(
                events_existing
            ),
            events_skipped=events_skipped,
            winning_bids_created=(
                winning_bids_created
            ),
            competing_bids_created=(
                competing_bids_created
            ),
            bids_existing=bids_existing,
            unknown_players=sorted(
                unknown_players
            ),
            unknown_members=sorted(
                unknown_members
            ),
            profiles_rebuilt=len(
                profiles
            ),
        )

    @classmethod
    def _synchronize_bids(
        cls,
        db: Session,
        *,
        board_event: LeagueBoardEvent,
        league_id: int,
        player: Player | None,
        item: dict[str, Any],
        event_type: str,
        to_member: LeagueMember | None,
        members_by_external_id: dict[
            int,
            LeagueMember,
        ],
        unknown_members: set[int],
    ) -> tuple[int, int, int]:
        winning_created = 0
        competing_created = 0
        existing = 0

        amount = (
            cls._safe_int(
                item.get(
                    "amount"
                )
            )
            or 0
        )

        has_winning_bid = (
            to_member is not None
            and event_type
            in {
                "market",
                "transfer",
            }
            and amount > 0
        )

        if has_winning_bid:
            created = cls._create_bid_if_missing(
                db=db,
                board_event=board_event,
                league_id=league_id,
                player=player,
                bidder_member=to_member,
                amount=amount,
                is_winning=True,
            )

            if created:
                winning_created += 1
            else:
                existing += 1

        bids = item.get(
            "bids"
        )

        if not isinstance(
            bids,
            list,
        ):
            return (
                winning_created,
                competing_created,
                existing,
            )

        for bid_data in bids:
            if not isinstance(
                bid_data,
                dict,
            ):
                continue

            bidder_external_id = (
                cls._extract_user_id(
                    bid_data.get(
                        "user"
                    )
                )
            )

            if bidder_external_id is None:
                continue

            bidder_member = (
                members_by_external_id.get(
                    bidder_external_id
                )
            )

            if bidder_member is None:
                unknown_members.add(
                    bidder_external_id
                )
                continue

            bid_amount = (
                cls._safe_int(
                    bid_data.get(
                        "amount"
                    )
                )
                or 0
            )

            if bid_amount <= 0:
                continue

            is_winning = (
                to_member is not None
                and bidder_member.id
                == to_member.id
                and bid_amount == amount
            )

            created = cls._create_bid_if_missing(
                db=db,
                board_event=board_event,
                league_id=league_id,
                player=player,
                bidder_member=(
                    bidder_member
                ),
                amount=bid_amount,
                is_winning=is_winning,
            )

            if not created:
                existing += 1
            elif is_winning:
                winning_created += 1
            else:
                competing_created += 1

        return (
            winning_created,
            competing_created,
            existing,
        )

    @staticmethod
    def _create_bid_if_missing(
        db: Session,
        *,
        board_event: LeagueBoardEvent,
        league_id: int,
        player: Player | None,
        bidder_member: LeagueMember,
        amount: int,
        is_winning: bool,
    ) -> bool:
        existing = (
            db.query(
                MarketBid
            )
            .filter(
                MarketBid.board_event_id
                == board_event.id,
                MarketBid.bidder_member_id
                == bidder_member.id,
                MarketBid.amount
                == amount,
                MarketBid.is_winning
                == is_winning,
            )
            .first()
        )

        if existing is not None:
            return False

        bid = MarketBid(
            board_event_id=(
                board_event.id
            ),
            league_id=league_id,
            player_id=(
                player.id
                if player is not None
                else None
            ),
            bidder_member_id=(
                bidder_member.id
            ),
            amount=amount,
            is_winning=is_winning,
        )

        db.add(
            bid
        )
        db.flush()

        return True

    @staticmethod
    def _extract_board(
        response: dict[str, Any],
    ) -> list[dict[str, Any]]:
        data = response.get(
            "data"
        )

        if not isinstance(
            data,
            dict,
        ):
            data = response

        league = data.get(
            "league"
        )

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

    @staticmethod
    def _get_members_by_external_id(
        db: Session,
        *,
        league_id: int,
    ) -> dict[int, LeagueMember]:
        members = (
            db.query(
                LeagueMember
            )
            .filter(
                LeagueMember.league_id
                == league_id,
                LeagueMember.external_id
                .is_not(None),
            )
            .all()
        )

        return {
            member.external_id: member
            for member in members
            if member.external_id
            is not None
        }

    @staticmethod
    def _get_players_by_external_id(
        db: Session,
    ) -> dict[int, Player]:
        players = (
            db.query(
                Player
            )
            .filter(
                Player.biwenger_id
                .is_not(None)
            )
            .all()
        )

        return {
            player.biwenger_id: player
            for player in players
            if player.biwenger_id
            is not None
        }

    @staticmethod
    def _extract_user_id(
        value: Any,
    ) -> int | None:
        if not isinstance(
            value,
            dict,
        ):
            return None

        return (
            LeagueActivitySyncService
            ._safe_int(
                value.get(
                    "id"
                )
            )
        )

    @staticmethod
    def _safe_int(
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
                return int(
                    value
                )
            except ValueError:
                return None

        return None

    @staticmethod
    def _timestamp_to_datetime(
        timestamp: int | None,
    ) -> datetime | None:
        if timestamp is None:
            return None

        try:
            return datetime.fromtimestamp(
                timestamp,
                tz=timezone.utc,
            )

        except (
            OverflowError,
            OSError,
            ValueError,
        ):
            return None

    @staticmethod
    def _build_fingerprint(
        *,
        league_id: int,
        event_type: str,
        operation_type: str | None,
        event_timestamp: int | None,
        player_external_id: int | None,
        from_external_id: int | None,
        to_external_id: int | None,
        amount: int,
        raw_item: dict[str, Any],
    ) -> str:
        fingerprint_data = {
            "league_id": league_id,
            "event_type": event_type,
            "operation_type": operation_type,
            "event_timestamp": event_timestamp,
            "player_external_id": (
                player_external_id
            ),
            "from_external_id": (
                from_external_id
            ),
            "to_external_id": (
                to_external_id
            ),
            "amount": amount,
            "raw_item": raw_item,
        }

        serialized = json.dumps(
            fingerprint_data,
            ensure_ascii=False,
            sort_keys=True,
            separators=(
                ",",
                ":",
            ),
        )

        return hashlib.sha256(
            serialized.encode(
                "utf-8"
            )
        ).hexdigest()