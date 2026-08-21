from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from app.providers.biwenger import BiwengerClient
from app.schemas.real_biwenger_data import (
    RealBiwengerDataResponse,
    RealBiwengerDifficultyMetric,
    RealBiwengerFixture,
    RealBiwengerFixtureDifficulty,
    RealBiwengerFixtureSide,
    RealBiwengerLeagueMember,
    RealBiwengerPlayer,
    RealBiwengerTeam,
)


class RealBiwengerDataService:
    POSITION_NAMES = {
        1: "goalkeeper",
        2: "defender",
        3: "midfielder",
        4: "forward",
        "1": "goalkeeper",
        "2": "defender",
        "3": "midfielder",
        "4": "forward",
        "goalkeeper": "goalkeeper",
        "defender": "defender",
        "midfielder": "midfielder",
        "forward": "forward",
    }

    def __init__(
        self,
        client: BiwengerClient,
    ) -> None:
        self.client = client

    def get_real_data(
        self,
        *,
        user_id: int,
        league_id: int,
        competition: str,
        score_id: int,
    ) -> RealBiwengerDataResponse:
        """
        Descarga y normaliza los datos de toda la liga.

        Fuentes utilizadas:

        - /user/{user_id}: usuario actual y su plantilla.
        - /league: clasificación y participantes.
        - /user/{manager_id}: perfil y plantilla de cada rival.
        - /market: mercado global.
        - Competition data: jugadores, equipos y partidos.
        """
        user_response = self.client.get_user_data(
            user_id=user_id,
            league_id=league_id,
        )

        league_response = self.client.get_league_data(
            user_id=user_id,
            league_id=league_id,
        )

        market_response = self.client.get_market(
            user_id=user_id,
            league_id=league_id,
        )

        competition_response = (
            self.client.get_competition_data(
                competition=competition,
                language="es",
                score_id=score_id,
            )
        )

        user_data = self._get_data_object(
            user_response
        )

        league_response_data = self._get_data_object(
            league_response
        )

        market_data = self._get_data_object(
            market_response
        )

        competition_data = self._get_data_object(
            competition_response
        )

        catalog_players = self._find_collection(
            competition_data,
            {
                "players",
            },
        )

        catalog_teams = self._find_collection(
            competition_data,
            {
                "teams",
                "clubs",
            },
        )

        player_catalog = self._build_index(
            catalog_players
        )

        team_catalog = self._build_index(
            catalog_teams
        )

        squad_entries = self._find_list(
            user_data,
            {
                "players",
                "squad",
            },
        )

        market_entries = self._extract_market_sales(
            market_data
        )

        squad = self._enrich_squad(
            entries=squad_entries,
            player_catalog=player_catalog,
            team_catalog=team_catalog,
        )

        market = self._enrich_market(
            entries=market_entries,
            league_id=league_id,
            player_catalog=player_catalog,
            team_catalog=team_catalog,
        )

        teams = self._build_teams(
            team_catalog
        )

        fixtures = self._build_fixtures(
            team_catalog
        )

        user_league_data = self._find_mapping(
            user_data,
            {
                "league",
            },
        )

        league_data = self._find_mapping(
            league_response_data,
            {
                "league",
            },
        )

        if not league_data:
            league_data = user_league_data

        account_data = self._find_mapping(
            user_data,
            {
                "account",
            },
        )

        league_name = self._string_value(
            league_data,
            "name",
            default=self._string_value(
                user_league_data,
                "name",
                default="Sin nombre",
            ),
        )

        user_name = self._string_value(
            user_data,
            "name",
            default=self._string_value(
                account_data,
                "name",
                default="Sin nombre",
            ),
        )

        balance = self._extract_balance(
            user_data=user_data,
            market_data=market_data,
        )

        current_matchday = (
            self._extract_current_matchday(
                user_data=user_data,
                competition_data=competition_data,
            )
        )

        members = self._build_league_members(
            current_user_id=user_id,
            league_id=league_id,
            league_response_data=(
                league_response_data
            ),
            current_user_data=user_data,
            current_user_squad=squad,
            current_user_balance=balance,
            player_catalog=player_catalog,
            team_catalog=team_catalog,
        )

        rivals_count = sum(
            1
            for member in members
            if not member.is_current_user
        )

        return RealBiwengerDataResponse(
            league_id=league_id,
            league_name=league_name,
            user_id=user_id,
            user_name=user_name,
            balance=balance,
            competition=competition,
            score_id=score_id,
            current_matchday=current_matchday,
            squad_count=len(squad),
            market_count=len(market),
            teams_count=len(teams),
            fixtures_count=len(fixtures),
            members_count=len(members),
            rivals_count=rivals_count,
            squad=squad,
            market=market,
            members=members,
            teams=teams,
            fixtures=fixtures,
        )

    @classmethod
    def _extract_market_sales(
        cls,
        market_data: Mapping[str, Any],
    ) -> list[Any]:
        """
        Extrae exclusivamente el mercado global.

        La respuesta real de /market contiene:

        {
            "status": {...},
            "sales": [...],
            "offers": [...],
            "auctions": [...]
        }
        """
        sales = market_data.get(
            "sales"
        )

        if not cls._is_sequence(sales):
            return []

        return list(sales)

    @classmethod
    def _extract_balance(
        cls,
        *,
        user_data: Mapping[str, Any],
        market_data: Mapping[str, Any],
    ) -> int:
        """
        Usa primero el balance de /market porque representa
        el saldo actual empleado para calcular las pujas.
        """
        market_status = market_data.get(
            "status"
        )

        if isinstance(
            market_status,
            Mapping,
        ):
            market_balance = cls._first_integer(
                market_status,
                (
                    "balance",
                ),
                default=None,
            )

            if market_balance is not None:
                return market_balance

        return cls._integer_value(
            user_data,
            "balance",
            default=0,
        )


    def _build_league_members(
        self,
        *,
        current_user_id: int,
        league_id: int,
        league_response_data: Mapping[str, Any],
        current_user_data: Mapping[str, Any],
        current_user_squad: list[
            RealBiwengerPlayer
        ],
        current_user_balance: int,
        player_catalog: dict[
            int,
            dict[str, Any],
        ],
        team_catalog: dict[
            int,
            dict[str, Any],
        ],
    ) -> list[RealBiwengerLeagueMember]:
        standings = self._find_list(
            league_response_data,
            {
                "standings",
            },
        )

        members: list[
            RealBiwengerLeagueMember
        ] = []

        processed_user_ids: set[int] = set()

        for index, standing_entry in enumerate(
            standings,
            start=1,
        ):
            if not isinstance(
                standing_entry,
                Mapping,
            ):
                continue

            manager_id = self._extract_manager_id(
                standing_entry
            )

            if (
                manager_id is None
                or manager_id in processed_user_ids
            ):
                continue

            processed_user_ids.add(
                manager_id
            )

            ranking_position = (
                self._first_integer(
                    standing_entry,
                    (
                        "position",
                        "rankingPosition",
                        "ranking_position",
                        "rank",
                    ),
                    default=index,
                )
                or index
            )

            if manager_id == current_user_id:
                member = self._build_league_member(
                    manager_id=manager_id,
                    current_user_id=(
                        current_user_id
                    ),
                    profile_data=(
                        current_user_data
                    ),
                    standing_data=(
                        standing_entry
                    ),
                    ranking_position=(
                        ranking_position
                    ),
                    squad=current_user_squad,
                    balance_override=(
                        current_user_balance
                    ),
                )

            else:
                manager_response = (
                    self.client.get_manager_data(
                        manager_id=manager_id,
                        current_user_id=(
                            current_user_id
                        ),
                        league_id=league_id,
                    )
                )

                manager_data = (
                    self._get_data_object(
                        manager_response
                    )
                )

                manager_squad_entries = (
                    self._find_list(
                        manager_data,
                        {
                            "players",
                            "squad",
                        },
                    )
                )

                manager_squad = (
                    self._enrich_squad(
                        entries=(
                            manager_squad_entries
                        ),
                        player_catalog=(
                            player_catalog
                        ),
                        team_catalog=(
                            team_catalog
                        ),
                    )
                )

                member = self._build_league_member(
                    manager_id=manager_id,
                    current_user_id=(
                        current_user_id
                    ),
                    profile_data=manager_data,
                    standing_data=(
                        standing_entry
                    ),
                    ranking_position=(
                        ranking_position
                    ),
                    squad=manager_squad,
                    balance_override=None,
                )

            members.append(
                member
            )

        if current_user_id not in processed_user_ids:
            members.append(
                self._build_league_member(
                    manager_id=current_user_id,
                    current_user_id=(
                        current_user_id
                    ),
                    profile_data=(
                        current_user_data
                    ),
                    standing_data={},
                    ranking_position=None,
                    squad=current_user_squad,
                    balance_override=(
                        current_user_balance
                    ),
                )
            )

        members.sort(
            key=lambda member: (
                member.ranking_position
                if (
                    member.ranking_position
                    is not None
                )
                else 999_999,
                member.user_name.lower(),
                member.user_id,
            )
        )

        return members

    def _build_league_member(
        self,
        *,
        manager_id: int,
        current_user_id: int,
        profile_data: Mapping[str, Any],
        standing_data: Mapping[str, Any],
        ranking_position: int | None,
        squad: list[RealBiwengerPlayer],
        balance_override: int | None,
    ) -> RealBiwengerLeagueMember:
        account_data = self._find_mapping(
            profile_data,
            {
                "account",
            },
        )

        user_name = (
            self._first_string(
                profile_data,
                (
                    "name",
                    "teamName",
                    "team_name",
                ),
                default=None,
            )
            or self._first_string(
                standing_data,
                (
                    "name",
                    "teamName",
                    "team_name",
                ),
                default=None,
            )
            or self._first_string(
                account_data,
                (
                    "name",
                ),
                default=None,
            )
            or f"Manager {manager_id}"
        )

        total_points = self._first_integer(
            profile_data,
            (
                "points",
                "totalPoints",
                "total_points",
            ),
            default=None,
        )

        if total_points is None:
            total_points = (
                self._first_integer(
                    standing_data,
                    (
                        "points",
                        "totalPoints",
                        "total_points",
                    ),
                    default=0,
                )
                or 0
            )

        if balance_override is not None:
            balance = balance_override

        else:
            balance = self._first_integer(
                profile_data,
                (
                    "balance",
                ),
                default=None,
            )

        return RealBiwengerLeagueMember(
            user_id=manager_id,
            user_name=user_name,
            account_id=self._first_integer(
                account_data,
                (
                    "id",
                ),
                default=None,
            ),
            balance=balance,
            total_points=total_points,
            ranking_position=(
                ranking_position
            ),
            role=self._first_string(
                profile_data,
                (
                    "role",
                ),
                default=None,
            ),
            join_date=self._first_integer(
                profile_data,
                (
                    "joinDate",
                    "join_date",
                ),
                default=None,
            ),
            last_access=self._first_integer(
                profile_data,
                (
                    "lastAccess",
                    "last_access",
                ),
                default=None,
            ),
            is_current_user=(
                manager_id
                == current_user_id
            ),
            squad=squad,
            squad_count=len(squad),
        )

    @classmethod
    def _extract_manager_id(
        cls,
        standing_entry: Mapping[str, Any],
    ) -> int | None:
        nested_user = standing_entry.get(
            "user"
        )

        if isinstance(
            nested_user,
            Mapping,
        ):
            nested_id = cls._first_integer(
                nested_user,
                (
                    "id",
                    "userID",
                    "userId",
                    "user_id",
                ),
                default=None,
            )

            if nested_id is not None:
                return nested_id

        return cls._first_integer(
            standing_entry,
            (
                "id",
                "userID",
                "userId",
                "user_id",
                "managerID",
                "managerId",
                "manager_id",
            ),
            default=None,
        )


    def _enrich_squad(
        self,
        *,
        entries: list[Any],
        player_catalog: dict[int, dict[str, Any]],
        team_catalog: dict[int, dict[str, Any]],
    ) -> list[RealBiwengerPlayer]:
        enriched: list[RealBiwengerPlayer] = []

        processed_player_ids: set[int] = set()

        for entry in entries:
            player_id = self._extract_player_id(
                entry
            )

            if (
                player_id is None
                or player_id in processed_player_ids
            ):
                continue

            player_data = player_catalog.get(
                player_id
            )

            if player_data is None:
                continue

            processed_player_ids.add(
                player_id
            )

            owner_data = self._extract_owner_data(
                entry
            )

            enriched.append(
                self._build_player(
                    player_id=player_id,
                    player_data=player_data,
                    team_catalog=team_catalog,
                    owner_id=self._extract_owner_id(
                        entry
                    ),
                    purchase_price=self._first_integer(
                        owner_data,
                        (
                            "price",
                            "amount",
                            "purchasePrice",
                            "purchase_price",
                        ),
                        default=None,
                    ),
                    purchase_date=self._first_integer(
                        owner_data,
                        (
                            "date",
                            "purchaseDate",
                            "purchase_date",
                        ),
                        default=None,
                    ),
                    clause=self._first_integer(
                        owner_data,
                        (
                            "clause",
                        ),
                        default=None,
                    ),
                    clause_locked_until=(
                        self._first_integer(
                            owner_data,
                            (
                                "clauseLockedUntil",
                                "clause_locked_until",
                            ),
                            default=None,
                        )
                    ),
                )
            )

        enriched.sort(
            key=lambda player: (
                self._position_order(
                    player.position
                ),
                player.name.lower(),
            )
        )

        return enriched

    def _enrich_market(
        self,
        *,
        entries: list[Any],
        league_id: int,
        player_catalog: dict[int, dict[str, Any]],
        team_catalog: dict[int, dict[str, Any]],
    ) -> list[RealBiwengerPlayer]:
        enriched: list[RealBiwengerPlayer] = []

        processed_player_ids: set[int] = set()

        for entry in entries:
            player_id = self._extract_player_id(
                entry
            )

            if (
                player_id is None
                or player_id in processed_player_ids
            ):
                continue

            player_data = player_catalog.get(
                player_id
            )

            if player_data is None:
                continue

            processed_player_ids.add(
                player_id
            )

            market_entry_id = (
                self._extract_market_entry_id(
                    entry=entry,
                    league_id=league_id,
                    player_id=player_id,
                )
            )

            enriched.append(
                self._build_player(
                    player_id=player_id,
                    player_data=player_data,
                    team_catalog=team_catalog,
                    owner_id=self._extract_owner_id(
                        entry
                    ),
                    market_entry_id=market_entry_id,
                    asking_price=(
                        self._extract_asking_price(
                            entry
                        )
                    ),
                    listed_at=self._extract_timestamp(
                        entry,
                        "date",
                    ),
                    expires_at=self._extract_timestamp(
                        entry,
                        "until",
                    ),
                )
            )

        enriched.sort(
            key=lambda player: (
                -(
                    player.asking_price
                    if player.asking_price is not None
                    else player.price
                ),
                player.name.lower(),
            )
        )

        return enriched

    def _build_player(
        self,
        *,
        player_id: int,
        player_data: Mapping[str, Any],
        team_catalog: dict[int, dict[str, Any]],
        owner_id: int | None,
        purchase_price: int | None = None,
        purchase_date: int | None = None,
        clause: int | None = None,
        clause_locked_until: int | None = None,
        market_entry_id: int | None = None,
        asking_price: int | None = None,
        listed_at: int | None = None,
        expires_at: int | None = None,
    ) -> RealBiwengerPlayer:
        team_id = self._extract_team_id(
            player_data
        )

        team_data = (
            team_catalog.get(
                team_id,
                {},
            )
            if team_id is not None
            else {}
        )

        position_value = self._first_value(
            player_data,
            (
                "position",
                "positionID",
                "positionId",
                "position_id",
            ),
        )

        return RealBiwengerPlayer(
            player_id=player_id,
            name=(
                self._first_string(
                    player_data,
                    (
                        "name",
                        "fullName",
                        "full_name",
                    ),
                    default=f"Jugador {player_id}",
                )
                or f"Jugador {player_id}"
            ),
            team_id=team_id,
            team_name=self._first_string(
                team_data,
                (
                    "name",
                    "shortName",
                    "short_name",
                ),
                default=None,
            ),
            photo_url=(
                self._build_asset_url(
                    self._first_string(
                        player_data,
                        (
                            "iconHero",
                            "icon_hero",
                            "photo",
                            "photoUrl",
                            "photo_url",
                        ),
                        default=None,
                    )
                )
                or (
                    "https://cdn.biwenger.com/"
                    "cdn-cgi/image/f=avif/"
                    f"i/p/{player_id}.png"
                )
            ),
            position=self._normalize_position(
                position_value
            ),
            price=(
                self._first_integer(
                    player_data,
                    (
                        "price",
                        "marketValue",
                        "market_value",
                        "value",
                    ),
                    default=0,
                )
                or 0
            ),
            fantasy_price=(
                self._first_integer(
                    player_data,
                    (
                        "fantasyPrice",
                        "fantasy_price",
                    ),
                    default=0,
                )
                or 0
            ),
            price_increment=(
                self._first_integer(
                    player_data,
                    (
                        "priceIncrement",
                        "price_increment",
                    ),
                    default=0,
                )
                or 0
            ),
            points=(
                self._first_integer(
                    player_data,
                    (
                        "points",
                        "totalPoints",
                        "total_points",
                    ),
                    default=0,
                )
                or 0
            ),
            previous_season_points=(
                self._first_integer(
                    player_data,
                    (
                        "pointsLastSeason",
                        "previousSeasonPoints",
                        "previous_season_points",
                    ),
                    default=0,
                )
                or 0
            ),
            average_points=(
                self._calculate_average_points(
                    player_data
                )
            ),
            matches_played=(
                self._calculate_matches_played(
                    player_data
                )
            ),
            injured=self._extract_injured(
                player_data
            ),
            status=self._extract_status(
                player_data
            ),
            status_info=self._extract_status_info(
                player_data
            ),
            status_changed_at=self._first_integer(
                player_data,
                (
                    "statusChange",
                    "status_changed_at",
                ),
                default=None,
            ),
            owner_id=owner_id,
            purchase_price=purchase_price,
            purchase_date=purchase_date,
            clause=clause,
            clause_locked_until=(
                clause_locked_until
            ),
            market_entry_id=market_entry_id,
            asking_price=asking_price,
            listed_at=listed_at,
            expires_at=expires_at,
        )

    @classmethod
    def _extract_team_id(
        cls,
        player_data: Mapping[str, Any],
    ) -> int | None:
        raw_team = player_data.get(
            "team"
        )

        if isinstance(
            raw_team,
            Mapping,
        ):
            nested_team_id = cls._first_integer(
                raw_team,
                (
                    "id",
                    "teamID",
                    "teamId",
                    "team_id",
                ),
                default=None,
            )

            if nested_team_id is not None:
                return nested_team_id

        return cls._first_integer(
            player_data,
            (
                "teamID",
                "teamId",
                "team_id",
                "team",
            ),
            default=None,
        )

    @classmethod
    def _extract_status_info(
        cls,
        player_data: Mapping[str, Any],
    ) -> str | None:
        status_info = cls._first_string(
            player_data,
            (
                "statusInfo",
                "status_info",
            ),
            default=None,
        )

        if status_info is not None:
            return status_info

        raw_status = player_data.get(
            "status"
        )

        if isinstance(
            raw_status,
            Mapping,
        ):
            return cls._first_string(
                raw_status,
                (
                    "description",
                    "info",
                    "name",
                ),
                default=None,
            )

        return None

    @classmethod
    def _build_teams(
        cls,
        team_catalog: dict[int, dict[str, Any]],
    ) -> list[RealBiwengerTeam]:
        teams: list[RealBiwengerTeam] = []

        for team_id, team_data in team_catalog.items():
            fixture_ids: list[int] = []

            raw_next_games = team_data.get(
                "nextGames"
            )

            if cls._is_sequence(
                raw_next_games
            ):
                for raw_game in raw_next_games:
                    if not isinstance(
                        raw_game,
                        Mapping,
                    ):
                        continue

                    fixture_id = cls._first_integer(
                        raw_game,
                        (
                            "id",
                        ),
                    )

                    if fixture_id is not None:
                        fixture_ids.append(
                            fixture_id
                        )

            teams.append(
                RealBiwengerTeam(
                    team_id=team_id,
                    name=(
                        cls._first_string(
                            team_data,
                            (
                                "name",
                                "shortName",
                                "short_name",
                            ),
                            default=f"Equipo {team_id}",
                        )
                        or f"Equipo {team_id}"
                    ),
                    slug=cls._first_string(
                        team_data,
                        (
                            "slug",
                        ),
                        default=None,
                    ),
                    logo_url=(
                        cls._build_asset_url(
                            cls._first_string(
                                team_data,
                                (
                                    "logo",
                                    "logoUrl",
                                    "logo_url",
                                    "icon",
                                    "image",
                                    "shield",
                                    "crest",
                                ),
                                default=None,
                            )
                        )
                        or (
                            "https://cdn.biwenger.com/"
                            "cdn-cgi/image/f=avif/"
                            f"i/t/{team_id}.png"
                        )
                    ),
                    next_fixture_ids=list(
                        dict.fromkeys(
                            fixture_ids
                        )
                    ),
                )
            )

        teams.sort(
            key=lambda team: (
                team.name.lower(),
                team.team_id,
            )
        )

        return teams

    @classmethod
    def _build_fixtures(
        cls,
        team_catalog: dict[int, dict[str, Any]],
    ) -> list[RealBiwengerFixture]:
        fixtures_by_id: dict[
            int,
            RealBiwengerFixture,
        ] = {}

        for team_data in team_catalog.values():
            raw_next_games = team_data.get(
                "nextGames"
            )

            if not cls._is_sequence(
                raw_next_games
            ):
                continue

            for raw_game in raw_next_games:
                if not isinstance(
                    raw_game,
                    Mapping,
                ):
                    continue

                fixture = cls._build_fixture(
                    raw_game
                )

                if fixture is None:
                    continue

                fixtures_by_id[
                    fixture.fixture_id
                ] = fixture

        fixtures = list(
            fixtures_by_id.values()
        )

        fixtures.sort(
            key=lambda fixture: (
                fixture.starts_at
                if fixture.starts_at is not None
                else 0,
                fixture.fixture_id,
            )
        )

        return fixtures

    @classmethod
    def _build_fixture(
        cls,
        raw_game: Mapping[str, Any],
    ) -> RealBiwengerFixture | None:
        fixture_id = cls._first_integer(
            raw_game,
            (
                "id",
            ),
        )

        if fixture_id is None:
            return None

        home_data = raw_game.get(
            "home"
        )

        away_data = raw_game.get(
            "away"
        )

        if not isinstance(
            home_data,
            Mapping,
        ):
            return None

        if not isinstance(
            away_data,
            Mapping,
        ):
            return None

        home_team_id = cls._first_integer(
            home_data,
            (
                "id",
            ),
        )

        away_team_id = cls._first_integer(
            away_data,
            (
                "id",
            ),
        )

        if (
            home_team_id is None
            or away_team_id is None
        ):
            return None

        competition_data = raw_game.get(
            "competition"
        )

        if not isinstance(
            competition_data,
            Mapping,
        ):
            competition_data = {}

        round_data = raw_game.get(
            "round"
        )

        if not isinstance(
            round_data,
            Mapping,
        ):
            round_data = {}

        return RealBiwengerFixture(
            fixture_id=fixture_id,
            competition_id=cls._first_integer(
                competition_data,
                (
                    "id",
                ),
            ),
            competition_name=cls._first_string(
                competition_data,
                (
                    "name",
                ),
                default=None,
            ),
            competition_slug=cls._first_string(
                competition_data,
                (
                    "slug",
                ),
                default=None,
            ),
            external_round_id=cls._first_integer(
                round_data,
                (
                    "id",
                ),
            ),
            matchday=cls._first_integer(
                round_data,
                (
                    "number",
                    "matchday",
                ),
                default=None,
            ),
            starts_at=cls._first_integer(
                raw_game,
                (
                    "date",
                    "timestamp",
                    "startsAt",
                    "starts_at",
                ),
            ),
            status=(
                cls._first_string(
                    raw_game,
                    (
                        "status",
                    ),
                    default="pending",
                )
                or "pending"
            ),
            home=cls._build_fixture_side(
                home_data
            ),
            away=cls._build_fixture_side(
                away_data
            ),
            preview=cls._optional_text(
                raw_game.get(
                    "preview"
                )
            ),
            summary=cls._optional_text(
                raw_game.get(
                    "summary"
                )
            ),
        )

    @classmethod
    def _build_fixture_side(
        cls,
        raw_side: Mapping[str, Any],
    ) -> RealBiwengerFixtureSide:
        team_id = (
            cls._first_integer(
                raw_side,
                (
                    "id",
                ),
                default=0,
            )
            or 0
        )

        raw_difficulty = raw_side.get(
            "difficulty"
        )

        if not isinstance(
            raw_difficulty,
            Mapping,
        ):
            raw_difficulty = {}

        return RealBiwengerFixtureSide(
            team_id=team_id,
            score=cls._first_integer(
                raw_side,
                (
                    "score",
                ),
                default=None,
            ),
            difficulty=(
                RealBiwengerFixtureDifficulty(
                    rating=(
                        cls._first_integer(
                            raw_difficulty,
                            (
                                "rating",
                            ),
                            default=50,
                        )
                        or 50
                    ),
                    form=cls._build_difficulty_metric(
                        raw_difficulty.get(
                            "form"
                        )
                    ),
                    goal_difference=(
                        cls._build_difficulty_metric(
                            raw_difficulty.get(
                                "goalDiff"
                            )
                        )
                    ),
                    home_away=(
                        cls._build_difficulty_metric(
                            raw_difficulty.get(
                                "homeAway"
                            )
                        )
                    ),
                    standings=(
                        cls._build_difficulty_metric(
                            raw_difficulty.get(
                                "standings"
                            )
                        )
                    ),
                )
            ),
        )

    @classmethod
    def _build_difficulty_metric(
        cls,
        raw_metric: Any,
    ) -> RealBiwengerDifficultyMetric:
        if not cls._is_sequence(
            raw_metric
        ):
            return RealBiwengerDifficultyMetric()

        values = list(
            raw_metric
        )

        raw_value = (
            values[0]
            if len(values) >= 1
            else 0
        )

        raw_weight = (
            values[1]
            if len(values) >= 2
            else 0
        )

        return RealBiwengerDifficultyMetric(
            value=(
                cls._safe_integer(
                    raw_value,
                    default=0,
                )
                or 0
            ),
            weight=(
                cls._safe_integer(
                    raw_weight,
                    default=0,
                )
                or 0
            ),
        )

    @classmethod
    def _extract_current_matchday(
        cls,
        *,
        user_data: Mapping[str, Any],
        competition_data: Mapping[str, Any],
    ) -> int | None:
        direct_values = [
            cls._first_integer(
                user_data,
                (
                    "currentMatchday",
                    "matchday",
                    "currentGameweek",
                    "gameweek",
                ),
            ),
            cls._first_integer(
                competition_data,
                (
                    "currentMatchday",
                    "matchday",
                    "currentGameweek",
                    "gameweek",
                ),
            ),
        ]

        for value in direct_values:
            if value is not None:
                return value

        return None

    @classmethod
    def _calculate_matches_played(
        cls,
        player_data: Mapping[str, Any],
    ) -> int:
        played_home = (
            cls._first_integer(
                player_data,
                (
                    "playedHome",
                    "played_home",
                ),
                default=0,
            )
            or 0
        )

        played_away = (
            cls._first_integer(
                player_data,
                (
                    "playedAway",
                    "played_away",
                ),
                default=0,
            )
            or 0
        )

        return played_home + played_away

    @classmethod
    def _calculate_average_points(
        cls,
        player_data: Mapping[str, Any],
    ) -> float:
        direct_average = cls._first_float(
            player_data,
            (
                "averagePoints",
                "average_points",
                "pointsAverage",
            ),
            default=-1.0,
        )

        if direct_average >= 0:
            return round(
                direct_average,
                2,
            )

        points = (
            cls._first_integer(
                player_data,
                (
                    "points",
                    "totalPoints",
                    "total_points",
                ),
                default=0,
            )
            or 0
        )

        matches_played = (
            cls._calculate_matches_played(
                player_data
            )
        )

        if matches_played <= 0:
            return 0.0

        return round(
            points / matches_played,
            2,
        )

    @classmethod
    def _normalize_position(
        cls,
        value: Any,
    ) -> str:
        normalized_value = (
            value.strip().lower()
            if isinstance(
                value,
                str,
            )
            else value
        )

        return cls.POSITION_NAMES.get(
            normalized_value,
            "unknown",
        )

    @staticmethod
    def _position_order(
        position: str,
    ) -> int:
        order = {
            "goalkeeper": 1,
            "defender": 2,
            "midfielder": 3,
            "forward": 4,
            "unknown": 5,
        }

        return order.get(
            position,
            5,
        )

    @classmethod
    def _extract_player_id(
        cls,
        entry: Any,
    ) -> int | None:
        if isinstance(
            entry,
            int,
        ):
            return entry

        if (
            isinstance(
                entry,
                str,
            )
            and entry.isdigit()
        ):
            return int(
                entry
            )

        if not isinstance(
            entry,
            Mapping,
        ):
            return None

        nested_player = entry.get(
            "player"
        )

        if isinstance(
            nested_player,
            Mapping,
        ):
            nested_id = cls._first_integer(
                nested_player,
                (
                    "id",
                    "playerID",
                    "playerId",
                    "player_id",
                ),
            )

            if nested_id is not None:
                return nested_id

        player_id = cls._first_integer(
            entry,
            (
                "playerID",
                "playerId",
                "player_id",
            ),
        )

        if player_id is not None:
            return player_id

        return cls._first_integer(
            entry,
            (
                "id",
            ),
        )

    @classmethod
    def _extract_owner_id(
        cls,
        entry: Any,
    ) -> int | None:
        if not isinstance(
            entry,
            Mapping,
        ):
            return None

        for owner_key in (
            "user",
            "owner",
            "seller",
        ):
            owner = entry.get(
                owner_key
            )

            if isinstance(
                owner,
                Mapping,
            ):
                owner_id = cls._first_integer(
                    owner,
                    (
                        "id",
                        "userID",
                        "userId",
                        "user_id",
                        "ownerID",
                        "ownerId",
                        "owner_id",
                    ),
                    default=None,
                )

                if owner_id is not None:
                    return owner_id

            if isinstance(
                owner,
                (
                    int,
                    str,
                ),
            ):
                parsed_owner_id = cls._safe_integer(
                    owner,
                    default=None,
                )

                if parsed_owner_id is not None:
                    return parsed_owner_id

        return cls._first_integer(
            entry,
            (
                "ownerID",
                "ownerId",
                "owner_id",
                "sellerID",
                "sellerId",
                "seller_id",
                "userID",
                "userId",
                "user_id",
            ),
            default=None,
        )


    @staticmethod
    def _extract_owner_data(
        entry: Any,
    ) -> dict[str, Any]:
        if not isinstance(
            entry,
            Mapping,
        ):
            return {}

        owner = entry.get(
            "owner"
        )

        if not isinstance(
            owner,
            Mapping,
        ):
            return {}

        return dict(
            owner
        )


    @classmethod
    def _extract_market_entry_id(
        cls,
        *,
        entry: Any,
        league_id: int,
        player_id: int,
    ) -> int:
        """
        El endpoint /market no devuelve siempre un ID
        independiente para la publicación.

        Si no existe, se crea un identificador estable usando
        el ID de la liga y el ID del jugador.
        """
        if isinstance(
            entry,
            Mapping,
        ):
            explicit_id = cls._first_integer(
                entry,
                (
                    "marketID",
                    "marketId",
                    "market_id",
                    "entryID",
                    "entryId",
                    "entry_id",
                    "saleID",
                    "saleId",
                    "sale_id",
                    "id",
                ),
                default=None,
            )

            if explicit_id is not None:
                return explicit_id

        return (
            int(league_id) << 32
        ) + int(player_id)

    @classmethod
    def _extract_asking_price(
        cls,
        entry: Any,
    ) -> int | None:
        if not isinstance(
            entry,
            Mapping,
        ):
            return None

        return cls._first_integer(
            entry,
            (
                "price",
                "amount",
                "askingPrice",
                "asking_price",
                "value",
            ),
            default=None,
        )

    @staticmethod
    def _extract_timestamp(
        entry: Any,
        key: str,
    ) -> int | None:
        if not isinstance(
            entry,
            Mapping,
        ):
            return None

        return RealBiwengerDataService._safe_integer(
            entry.get(
                key
            ),
            default=None,
        )

    @staticmethod
    def _extract_injured(
        player_data: Mapping[str, Any],
    ) -> bool:
        injured = player_data.get(
            "injured"
        )

        if isinstance(
            injured,
            bool,
        ):
            return injured

        status = str(
            player_data.get(
                "status",
                "",
            )
        ).lower()

        return status in {
            "injured",
            "lesionado",
            "doubt",
            "doubtful",
            "questionable",
        }

    @staticmethod
    def _extract_status(
        player_data: Mapping[str, Any],
    ) -> str:
        status = player_data.get(
            "status"
        )

        if status is None:
            return "ok"

        if isinstance(
            status,
            Mapping,
        ):
            return str(
                status.get(
                    "type"
                )
                or status.get(
                    "name"
                )
                or "ok"
            )

        return str(
            status
        )

    @classmethod
    def _build_index(
        cls,
        collection: list[Any] | dict[str, Any],
    ) -> dict[int, dict[str, Any]]:
        result: dict[
            int,
            dict[str, Any],
        ] = {}

        if isinstance(
            collection,
            Mapping,
        ):
            iterable = collection.items()

        else:
            iterable = enumerate(
                collection
            )

        for key, value in iterable:
            if not isinstance(
                value,
                Mapping,
            ):
                continue

            item = dict(
                value
            )

            item_id = cls._first_integer(
                item,
                (
                    "id",
                    "playerID",
                    "playerId",
                    "teamID",
                    "teamId",
                ),
            )

            if item_id is None:
                item_id = cls._safe_integer(
                    key,
                    default=None,
                )

            if item_id is None:
                continue

            result[
                item_id
            ] = item

        return result

    @staticmethod
    def _get_data_object(
        response: dict[str, Any],
    ) -> dict[str, Any]:
        data = response.get(
            "data",
            response,
        )

        if not isinstance(
            data,
            Mapping,
        ):
            return {}

        return dict(
            data
        )

    @classmethod
    def _find_collection(
        cls,
        data: Any,
        possible_keys: set[str],
    ) -> list[Any] | dict[str, Any]:
        normalized_keys = {
            key.lower()
            for key in possible_keys
        }

        if isinstance(
            data,
            Mapping,
        ):
            for key, value in data.items():
                if (
                    str(key).lower()
                    in normalized_keys
                    and isinstance(
                        value,
                        (
                            list,
                            dict,
                        ),
                    )
                ):
                    return value

            for value in data.values():
                result = cls._find_collection(
                    value,
                    normalized_keys,
                )

                if result:
                    return result

        elif cls._is_sequence(
            data
        ):
            for item in data:
                result = cls._find_collection(
                    item,
                    normalized_keys,
                )

                if result:
                    return result

        return []

    @classmethod
    def _find_list(
        cls,
        data: Any,
        possible_keys: set[str],
    ) -> list[Any]:
        result = cls._find_collection(
            data,
            possible_keys,
        )

        if isinstance(
            result,
            list,
        ):
            return result

        if isinstance(
            result,
            Mapping,
        ):
            return list(
                result.values()
            )

        return []

    @classmethod
    def _find_mapping(
        cls,
        data: Any,
        possible_keys: set[str],
    ) -> dict[str, Any]:
        normalized_keys = {
            key.lower()
            for key in possible_keys
        }

        if isinstance(
            data,
            Mapping,
        ):
            for key, value in data.items():
                if (
                    str(key).lower()
                    in normalized_keys
                    and isinstance(
                        value,
                        Mapping,
                    )
                ):
                    return dict(
                        value
                    )

            for value in data.values():
                result = cls._find_mapping(
                    value,
                    normalized_keys,
                )

                if result:
                    return result

        return {}

    @staticmethod
    def _first_value(
        data: Mapping[str, Any],
        keys: tuple[str, ...],
    ) -> Any:
        for key in keys:
            if key in data:
                return data[
                    key
                ]

        return None

    @classmethod
    def _first_integer(
        cls,
        data: Mapping[str, Any],
        keys: tuple[str, ...],
        default: int | None = None,
    ) -> int | None:
        value = cls._first_value(
            data,
            keys,
        )

        return cls._safe_integer(
            value,
            default=default,
        )

    @staticmethod
    def _safe_integer(
        value: Any,
        *,
        default: int | None,
    ) -> int | None:
        if value is None:
            return default

        try:
            return int(
                value
            )

        except (
            TypeError,
            ValueError,
        ):
            return default

    @classmethod
    def _first_float(
        cls,
        data: Mapping[str, Any],
        keys: tuple[str, ...],
        default: float = 0.0,
    ) -> float:
        value = cls._first_value(
            data,
            keys,
        )

        if value is None:
            return default

        try:
            return float(
                value
            )

        except (
            TypeError,
            ValueError,
        ):
            return default

    @classmethod
    def _first_string(
        cls,
        data: Mapping[str, Any],
        keys: tuple[str, ...],
        default: str | None,
    ) -> str | None:
        value = cls._first_value(
            data,
            keys,
        )

        if value is None:
            return default

        return str(
            value
        )

    @staticmethod
    def _build_asset_url(
        value: str | None,
    ) -> str | None:
        """
        Convierte una ruta relativa de Biwenger en una URL
        completa del CDN. Conserva las URLs absolutas.
        """
        if value is None:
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

        return (
            "https://cdn.biwenger.com/"
            + normalized.lstrip("/")
        )

    @staticmethod
    def _optional_text(
        value: Any,
    ) -> str | None:
        if value is None:
            return None

        if isinstance(
            value,
            str,
        ):
            text = value.strip()

            return text or None

        return str(
            value
        )

    @staticmethod
    def _string_value(
        data: Mapping[str, Any],
        key: str,
        *,
        default: str,
    ) -> str:
        value = data.get(
            key
        )

        return (
            str(
                value
            )
            if value is not None
            else default
        )

    @staticmethod
    def _integer_value(
        data: Mapping[str, Any],
        key: str,
        *,
        default: int,
    ) -> int:
        value = data.get(
            key
        )

        parsed = (
            RealBiwengerDataService
            ._safe_integer(
                value,
                default=default,
            )
        )

        return (
            parsed
            if parsed is not None
            else default
        )

    @staticmethod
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