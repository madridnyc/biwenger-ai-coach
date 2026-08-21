from __future__ import annotations

import secrets
from datetime import datetime, timezone

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.constants import SyncStatus
from app.core.security import hash_password
from app.models.competition import Competition
from app.models.fixture import Fixture
from app.models.league import League
from app.models.league_member import LeagueMember
from app.models.market_player import MarketPlayer
from app.models.player import Player
from app.models.player_snapshot import PlayerSnapshot
from app.models.squad_player import SquadPlayer
from app.models.sync_run import SyncRun
from app.models.team import Team
from app.models.user import User
from app.schemas.real_biwenger_data import (
    RealBiwengerDataResponse,
    RealBiwengerFixture,
    RealBiwengerLeagueMember,
    RealBiwengerPlayer,
    RealBiwengerTeam,
)
from app.schemas.real_biwenger_sync import (
    RealBiwengerSyncResponse,
)


class RealBiwengerSyncService:
    PROVIDER_NAME = "biwenger_real"

    def synchronize(
        self,
        db: Session,
        *,
        real_data: RealBiwengerDataResponse,
        email: str,
    ) -> RealBiwengerSyncResponse:
        started_at = datetime.now(timezone.utc)

        sync_run = SyncRun(
            provider=self.PROVIDER_NAME,
            status=SyncStatus.RUNNING,
        )

        db.add(sync_run)
        db.commit()
        db.refresh(sync_run)

        try:
            competition, competition_created = (
                self._get_or_create_competition(
                    db=db,
                    competition_slug=real_data.competition,
                )
            )

            league, league_created = (
                self._get_or_create_league(
                    db=db,
                    competition=competition,
                    real_data=real_data,
                )
            )

            user, user_created = (
                self._get_or_create_user(
                    db=db,
                    real_data=real_data,
                    email=email,
                )
            )

            current_real_member = (
                self._find_current_real_member(
                    real_data
                )
            )

            league_member, league_member_created = (
                self._get_or_create_league_member(
                    db=db,
                    league=league,
                    user=user,
                    real_data=real_data,
                    current_real_member=(
                        current_real_member
                    ),
                )
            )

            all_real_players = (
                self._merge_all_real_players(
                    real_data=real_data
                )
            )

            (
                teams_by_external_id,
                teams_created,
                teams_updated,
            ) = self._synchronize_teams(
                db=db,
                competition=competition,
                real_teams=real_data.teams,
                real_players=all_real_players,
            )

            (
                fixtures_created,
                fixtures_updated,
                fixtures_skipped,
            ) = self._synchronize_fixtures(
                db=db,
                competition=competition,
                real_fixtures=real_data.fixtures,
                teams_by_external_id=(
                    teams_by_external_id
                ),
            )

            (
                players_by_biwenger_id,
                players_created,
                players_updated,
                snapshots_created,
            ) = self._synchronize_players(
                db=db,
                sync_run=sync_run,
                real_players=all_real_players,
                teams_by_external_id=(
                    teams_by_external_id
                ),
            )

            (
                squad_players_created,
                squad_players_updated,
                squad_players_removed,
            ) = self._synchronize_squad(
                db=db,
                league_member=league_member,
                real_squad=real_data.squad,
                players_by_biwenger_id=(
                    players_by_biwenger_id
                ),
            )

            (
                members_created,
                members_updated,
                rival_users_created,
                rival_users_updated,
                rival_squads_synced,
                rival_squad_players_created,
                rival_squad_players_updated,
                rival_squad_players_removed,
            ) = self._synchronize_rivals(
                db=db,
                league=league,
                real_data=real_data,
                current_user=user,
                current_league_member=league_member,
                players_by_biwenger_id=(
                    players_by_biwenger_id
                ),
            )

            (
                market_players_created,
                market_players_updated,
                market_players_expired,
            ) = self._synchronize_market(
                db=db,
                league=league,
                league_member=league_member,
                real_market=real_data.market,
                players_by_biwenger_id=(
                    players_by_biwenger_id
                ),
            )

            sync_run.status = SyncStatus.COMPLETED
            sync_run.finished_at = datetime.now(
                timezone.utc
            )
            sync_run.duration_ms = int(
                (
                    sync_run.finished_at
                    - started_at
                ).total_seconds()
                * 1000
            )
            sync_run.error_message = None

            db.commit()

            return RealBiwengerSyncResponse(
                competition_id=competition.id,
                league_id=league.id,
                user_id=user.id,
                league_member_id=league_member.id,
                competition_created=(
                    competition_created
                ),
                league_created=league_created,
                user_created=user_created,
                league_member_created=(
                    league_member_created
                ),
                teams_created=teams_created,
                teams_updated=teams_updated,
                fixtures_created=fixtures_created,
                fixtures_updated=fixtures_updated,
                fixtures_skipped=fixtures_skipped,
                players_created=players_created,
                players_updated=players_updated,
                squad_players_created=(
                    squad_players_created
                ),
                squad_players_updated=(
                    squad_players_updated
                ),
                squad_players_removed=(
                    squad_players_removed
                ),
                market_players_created=(
                    market_players_created
                ),
                market_players_updated=(
                    market_players_updated
                ),
                market_players_expired=(
                    market_players_expired
                ),
                snapshots_created=snapshots_created,
                members_created=members_created,
                members_updated=members_updated,
                rival_users_created=(
                    rival_users_created
                ),
                rival_users_updated=(
                    rival_users_updated
                ),
                rival_squads_synced=(
                    rival_squads_synced
                ),
                rival_squad_players_created=(
                    rival_squad_players_created
                ),
                rival_squad_players_updated=(
                    rival_squad_players_updated
                ),
                rival_squad_players_removed=(
                    rival_squad_players_removed
                ),
                balance=league_member.balance,
                squad_count=len(real_data.squad),
                market_count=len(real_data.market),
                teams_count=len(real_data.teams),
                fixtures_count=len(
                    real_data.fixtures
                ),
                members_count=(
                    real_data.members_count
                ),
                rivals_count=(
                    real_data.rivals_count
                ),
            )

        except Exception as error:
            db.rollback()

            failed_sync_run = db.get(
                SyncRun,
                sync_run.id,
            )

            if failed_sync_run is not None:
                failed_sync_run.status = (
                    SyncStatus.FAILED
                )
                failed_sync_run.finished_at = (
                    datetime.now(
                        timezone.utc
                    )
                )
                failed_sync_run.duration_ms = int(
                    (
                        failed_sync_run.finished_at
                        - started_at
                    ).total_seconds()
                    * 1000
                )
                failed_sync_run.error_message = (
                    str(error)[:500]
                )

                db.commit()

            if isinstance(
                error,
                SQLAlchemyError,
            ):
                raise RuntimeError(
                    "No se pudieron guardar los "
                    "datos reales de Biwenger."
                ) from error

            raise

    @staticmethod
    def _get_or_create_competition(
        db: Session,
        *,
        competition_slug: str,
    ) -> tuple[Competition, bool]:
        competition_name = (
            competition_slug
            .replace("-", " ")
            .title()
        )

        competition = (
            db.query(Competition)
            .filter(
                Competition.name
                == competition_name
            )
            .first()
        )

        if competition is not None:
            competition.country = "España"

            return competition, False

        competition = Competition(
            name=competition_name,
            country="España",
            season="current",
        )

        db.add(competition)
        db.flush()

        return competition, True

    @staticmethod
    def _get_or_create_league(
        db: Session,
        *,
        competition: Competition,
        real_data: RealBiwengerDataResponse,
    ) -> tuple[League, bool]:
        league = (
            db.query(League)
            .filter(
                League.external_id
                == real_data.league_id
            )
            .first()
        )

        if league is not None:
            league.name = real_data.league_name
            league.competition_id = (
                competition.id
            )
            league.current_matchday = (
                real_data.current_matchday
            )

            return league, False

        league = League(
            external_id=real_data.league_id,
            name=real_data.league_name,
            competition_id=competition.id,
            current_matchday=(
                real_data.current_matchday
            ),
        )

        db.add(league)
        db.flush()

        return league, True

    @staticmethod
    def _get_or_create_user(
        db: Session,
        *,
        real_data: RealBiwengerDataResponse,
        email: str,
    ) -> tuple[User, bool]:
        normalized_email = (
            email.strip().lower()
        )

        user = (
            db.query(User)
            .filter(
                User.external_id
                == real_data.user_id
            )
            .first()
        )

        if user is None:
            user = (
                db.query(User)
                .filter(
                    User.email
                    == normalized_email
                )
                .first()
            )

        if user is not None:
            user.external_id = real_data.user_id
            user.username = real_data.user_name
            user.email = normalized_email
            user.is_active = True

            return user, False

        username = real_data.user_name.strip()

        existing_username = (
            db.query(User)
            .filter(
                User.username == username
            )
            .first()
        )

        if existing_username is not None:
            username = (
                f"{username}_"
                f"{real_data.user_id}"
            )

        random_password = (
            secrets.token_urlsafe(32)
        )

        user = User(
            external_id=real_data.user_id,
            username=username,
            email=normalized_email,
            hashed_password=hash_password(
                random_password
            ),
            avatar_url=None,
            is_active=True,
            is_superuser=False,
        )

        db.add(user)
        db.flush()

        return user, True

    @staticmethod
    def _get_or_create_league_member(
        db: Session,
        *,
        league: League,
        user: User,
        real_data: RealBiwengerDataResponse,
        current_real_member: (
            RealBiwengerLeagueMember | None
        ),
    ) -> tuple[LeagueMember, bool]:
        league_member = (
            db.query(LeagueMember)
            .filter(
                LeagueMember.league_id
                == league.id,
                LeagueMember.user_id
                == user.id,
            )
            .first()
        )

        total_points = (
            current_real_member.total_points
            if current_real_member is not None
            else 0
        )

        ranking_position = (
            current_real_member.ranking_position
            if current_real_member is not None
            else None
        )

        if league_member is not None:
            league_member.external_id = (
                real_data.user_id
            )
            league_member.team_name = (
                real_data.user_name
            )
            league_member.balance = (
                real_data.balance
            )
            league_member.total_points = (
                total_points
            )
            league_member.ranking_position = (
                ranking_position
            )

            return league_member, False

        league_member = LeagueMember(
            external_id=real_data.user_id,
            league_id=league.id,
            user_id=user.id,
            team_name=real_data.user_name,
            balance=real_data.balance,
            total_points=total_points,
            ranking_position=ranking_position,
        )

        db.add(league_member)
        db.flush()

        return league_member, True

    @staticmethod
    def _find_current_real_member(
        real_data: RealBiwengerDataResponse,
    ) -> RealBiwengerLeagueMember | None:
        for member in real_data.members:
            if (
                member.is_current_user
                or member.user_id
                == real_data.user_id
            ):
                return member

        return None

    @classmethod
    def _merge_all_real_players(
        cls,
        *,
        real_data: RealBiwengerDataResponse,
    ) -> list[RealBiwengerPlayer]:
        players_by_id: dict[
            int,
            RealBiwengerPlayer,
        ] = {}

        for member in real_data.members:
            for real_player in member.squad:
                players_by_id[
                    real_player.player_id
                ] = real_player

        for real_player in real_data.squad:
            players_by_id[
                real_player.player_id
            ] = real_player

        for real_player in real_data.market:
            players_by_id.setdefault(
                real_player.player_id,
                real_player,
            )

        return list(
            players_by_id.values()
        )


    @staticmethod
    def _merge_real_players(
        *,
        squad: list[RealBiwengerPlayer],
        market: list[RealBiwengerPlayer],
    ) -> list[RealBiwengerPlayer]:
        players_by_id: dict[
            int,
            RealBiwengerPlayer,
        ] = {}

        for real_player in squad:
            players_by_id[
                real_player.player_id
            ] = real_player

        for real_player in market:
            players_by_id.setdefault(
                real_player.player_id,
                real_player,
            )

        return list(
            players_by_id.values()
        )


    @classmethod
    def _synchronize_rivals(
        cls,
        db: Session,
        *,
        league: League,
        real_data: RealBiwengerDataResponse,
        current_user: User,
        current_league_member: LeagueMember,
        players_by_biwenger_id: dict[
            int,
            Player,
        ],
    ) -> tuple[
        int,
        int,
        int,
        int,
        int,
        int,
        int,
        int,
    ]:
        members_created = 0
        members_updated = 0
        rival_users_created = 0
        rival_users_updated = 0
        rival_squads_synced = 0
        rival_squad_players_created = 0
        rival_squad_players_updated = 0
        rival_squad_players_removed = 0

        for real_member in real_data.members:
            if (
                real_member.is_current_user
                or real_member.user_id
                == real_data.user_id
            ):
                current_league_member.team_name = (
                    real_member.user_name
                )
                current_league_member.total_points = (
                    real_member.total_points
                )
                current_league_member.ranking_position = (
                    real_member.ranking_position
                )

                if real_member.balance is not None:
                    current_league_member.balance = (
                        real_member.balance
                    )

                continue

            rival_user, user_created = (
                cls._get_or_create_rival_user(
                    db=db,
                    real_member=real_member,
                )
            )

            if user_created:
                rival_users_created += 1
            else:
                rival_users_updated += 1

            rival_member, member_created = (
                cls._get_or_create_rival_member(
                    db=db,
                    league=league,
                    user=rival_user,
                    real_member=real_member,
                )
            )

            if member_created:
                members_created += 1
            else:
                members_updated += 1

            (
                created,
                updated,
                removed,
            ) = cls._synchronize_squad(
                db=db,
                league_member=rival_member,
                real_squad=real_member.squad,
                players_by_biwenger_id=(
                    players_by_biwenger_id
                ),
            )

            rival_squads_synced += 1
            rival_squad_players_created += (
                created
            )
            rival_squad_players_updated += (
                updated
            )
            rival_squad_players_removed += (
                removed
            )

        return (
            members_created,
            members_updated,
            rival_users_created,
            rival_users_updated,
            rival_squads_synced,
            rival_squad_players_created,
            rival_squad_players_updated,
            rival_squad_players_removed,
        )

    @classmethod
    def _get_or_create_rival_user(
        cls,
        db: Session,
        *,
        real_member: RealBiwengerLeagueMember,
    ) -> tuple[User, bool]:
        user = (
            db.query(User)
            .filter(
                User.external_id
                == real_member.user_id
            )
            .first()
        )

        shadow_email = (
            f"biwenger.rival."
            f"{real_member.user_id}"
            "@local.invalid"
        )

        if user is not None:
            user.username = (
                cls._build_unique_username(
                    db=db,
                    requested_name=(
                        real_member.user_name
                    ),
                    external_id=(
                        real_member.user_id
                    ),
                    excluded_user_id=user.id,
                )
            )
            user.is_active = True

            if (
                not user.email
                or user.email.endswith(
                    "@local.invalid"
                )
            ):
                user.email = shadow_email

            return user, False

        username = cls._build_unique_username(
            db=db,
            requested_name=(
                real_member.user_name
            ),
            external_id=real_member.user_id,
            excluded_user_id=None,
        )

        random_password = (
            secrets.token_urlsafe(32)
        )

        user = User(
            external_id=real_member.user_id,
            username=username,
            email=shadow_email,
            hashed_password=hash_password(
                random_password
            ),
            avatar_url=None,
            is_active=True,
            is_superuser=False,
        )

        db.add(user)
        db.flush()

        return user, True

    @staticmethod
    def _get_or_create_rival_member(
        db: Session,
        *,
        league: League,
        user: User,
        real_member: RealBiwengerLeagueMember,
    ) -> tuple[LeagueMember, bool]:
        league_member = (
            db.query(LeagueMember)
            .filter(
                LeagueMember.league_id
                == league.id,
                LeagueMember.external_id
                == real_member.user_id,
            )
            .first()
        )

        if league_member is None:
            league_member = (
                db.query(LeagueMember)
                .filter(
                    LeagueMember.league_id
                    == league.id,
                    LeagueMember.user_id
                    == user.id,
                )
                .first()
            )

        if league_member is not None:
            league_member.external_id = (
                real_member.user_id
            )
            league_member.user_id = user.id
            league_member.team_name = (
                real_member.user_name
            )
            league_member.total_points = (
                real_member.total_points
            )
            league_member.ranking_position = (
                real_member.ranking_position
            )

            if real_member.balance is not None:
                league_member.balance = (
                    real_member.balance
                )

            return league_member, False

        league_member = LeagueMember(
            external_id=real_member.user_id,
            league_id=league.id,
            user_id=user.id,
            team_name=real_member.user_name,
            balance=(
                real_member.balance
                if real_member.balance is not None
                else 0
            ),
            total_points=real_member.total_points,
            ranking_position=(
                real_member.ranking_position
            ),
        )

        db.add(league_member)
        db.flush()

        return league_member, True

    @staticmethod
    def _build_unique_username(
        db: Session,
        *,
        requested_name: str,
        external_id: int,
        excluded_user_id: int | None,
    ) -> str:
        base_name = (
            requested_name.strip()
            or f"Manager_{external_id}"
        )

        candidate = base_name

        query = (
            db.query(User)
            .filter(
                User.username == candidate
            )
        )

        if excluded_user_id is not None:
            query = query.filter(
                User.id != excluded_user_id
            )

        if query.first() is None:
            return candidate

        candidate = (
            f"{base_name}_{external_id}"
        )

        suffix = 2

        while True:
            query = (
                db.query(User)
                .filter(
                    User.username == candidate
                )
            )

            if excluded_user_id is not None:
                query = query.filter(
                    User.id != excluded_user_id
                )

            if query.first() is None:
                return candidate

            candidate = (
                f"{base_name}_{external_id}_"
                f"{suffix}"
            )
            suffix += 1


    @staticmethod
    def _synchronize_teams(
        db: Session,
        *,
        competition: Competition,
        real_teams: list[
            RealBiwengerTeam
        ],
        real_players: list[
            RealBiwengerPlayer
        ],
    ) -> tuple[dict[int, Team], int, int]:
        teams_created = 0
        teams_updated = 0

        teams_by_external_id: dict[
            int,
            Team,
        ] = {}

        team_data: dict[
            int,
            tuple[
                str,
                str | None,
                str | None,
            ],
        ] = {}

        for real_team in real_teams:
            team_data[
                real_team.team_id
            ] = (
                real_team.name,
                real_team.slug,
                real_team.logo_url,
            )

        for real_player in real_players:
            if real_player.team_id is None:
                continue

            if (
                real_player.team_id
                in team_data
            ):
                continue

            team_data[
                real_player.team_id
            ] = (
                real_player.team_name
                or (
                    f"Equipo "
                    f"{real_player.team_id}"
                ),
                None,
                (
                    "https://cdn.biwenger.com/"
                    "cdn-cgi/image/f=avif/"
                    f"i/t/{real_player.team_id}.png"
                ),
            )

        for (
            external_id,
            (
                team_name,
                team_slug,
                team_logo_url,
            ),
        ) in team_data.items():
            team = (
                db.query(Team)
                .filter(
                    Team.external_id
                    == external_id
                )
                .first()
            )

            short_name = (
                team_slug[:20]
                if team_slug
                else None
            )

            resolved_logo_url = (
                team_logo_url
                or (
                    "https://cdn.biwenger.com/"
                    "cdn-cgi/image/f=avif/"
                    f"i/t/{external_id}.png"
                )
            )

            if team is None:
                team = Team(
                    external_id=external_id,
                    name=team_name,
                    short_name=short_name,
                    country="España",
                    logo_url=resolved_logo_url,
                    competition_id=(
                        competition.id
                    ),
                )

                db.add(team)
                db.flush()

                teams_created += 1

            else:
                team.name = team_name
                team.short_name = short_name
                team.country = "España"
                team.logo_url = (
                    resolved_logo_url
                )
                team.competition_id = (
                    competition.id
                )

                teams_updated += 1

            teams_by_external_id[
                external_id
            ] = team

        return (
            teams_by_external_id,
            teams_created,
            teams_updated,
        )

    @classmethod
    def _synchronize_fixtures(
        cls,
        db: Session,
        *,
        competition: Competition,
        real_fixtures: list[
            RealBiwengerFixture
        ],
        teams_by_external_id: dict[
            int,
            Team,
        ],
    ) -> tuple[int, int, int]:
        created = 0
        updated = 0
        skipped = 0

        for real_fixture in real_fixtures:
            home_team = (
                teams_by_external_id.get(
                    real_fixture.home.team_id
                )
            )

            away_team = (
                teams_by_external_id.get(
                    real_fixture.away.team_id
                )
            )

            if (
                home_team is None
                or away_team is None
            ):
                skipped += 1
                continue

            fixture = (
                db.query(Fixture)
                .filter(
                    Fixture.external_id
                    == real_fixture.fixture_id
                )
                .first()
            )

            starts_at = (
                cls._timestamp_to_datetime(
                    real_fixture.starts_at
                )
            )

            if fixture is None:
                fixture = Fixture(
                    external_id=(
                        real_fixture.fixture_id
                    ),
                    competition_id=(
                        competition.id
                    ),
                    external_competition_id=(
                        real_fixture
                        .competition_id
                    ),
                    external_round_id=(
                        real_fixture
                        .external_round_id
                    ),
                    matchday=(
                        real_fixture.matchday
                    ),
                    home_team_id=home_team.id,
                    away_team_id=away_team.id,
                    starts_at=starts_at,
                    status=real_fixture.status,
                    home_score=(
                        real_fixture.home.score
                    ),
                    away_score=(
                        real_fixture.away.score
                    ),
                    preview=real_fixture.preview,
                    summary=real_fixture.summary,
                )

                cls._apply_fixture_difficulty(
                    fixture=fixture,
                    real_fixture=real_fixture,
                )

                db.add(fixture)
                db.flush()

                created += 1

            else:
                fixture.competition_id = (
                    competition.id
                )
                fixture.external_competition_id = (
                    real_fixture
                    .competition_id
                )
                fixture.external_round_id = (
                    real_fixture
                    .external_round_id
                )
                fixture.matchday = (
                    real_fixture.matchday
                )
                fixture.home_team_id = (
                    home_team.id
                )
                fixture.away_team_id = (
                    away_team.id
                )
                fixture.starts_at = starts_at
                fixture.status = (
                    real_fixture.status
                )
                fixture.home_score = (
                    real_fixture.home.score
                )
                fixture.away_score = (
                    real_fixture.away.score
                )
                fixture.preview = (
                    real_fixture.preview
                )
                fixture.summary = (
                    real_fixture.summary
                )

                cls._apply_fixture_difficulty(
                    fixture=fixture,
                    real_fixture=real_fixture,
                )

                updated += 1

        return created, updated, skipped

    @staticmethod
    def _apply_fixture_difficulty(
        *,
        fixture: Fixture,
        real_fixture: RealBiwengerFixture,
    ) -> None:
        home_difficulty = (
            real_fixture.home.difficulty
        )

        away_difficulty = (
            real_fixture.away.difficulty
        )

        fixture.home_difficulty_rating = (
            home_difficulty.rating
        )

        fixture.away_difficulty_rating = (
            away_difficulty.rating
        )

        fixture.home_form_value = (
            home_difficulty.form.value
        )

        fixture.home_form_weight = (
            home_difficulty.form.weight
        )

        fixture.away_form_value = (
            away_difficulty.form.value
        )

        fixture.away_form_weight = (
            away_difficulty.form.weight
        )

        fixture.home_goal_difference_value = (
            home_difficulty
            .goal_difference
            .value
        )

        fixture.home_goal_difference_weight = (
            home_difficulty
            .goal_difference
            .weight
        )

        fixture.away_goal_difference_value = (
            away_difficulty
            .goal_difference
            .value
        )

        fixture.away_goal_difference_weight = (
            away_difficulty
            .goal_difference
            .weight
        )

        fixture.home_away_value = (
            home_difficulty.home_away.value
        )

        fixture.home_away_weight = (
            home_difficulty.home_away.weight
        )

        fixture.away_home_away_value = (
            away_difficulty.home_away.value
        )

        fixture.away_home_away_weight = (
            away_difficulty
            .home_away
            .weight
        )

        fixture.home_standings_value = (
            home_difficulty
            .standings
            .value
        )

        fixture.home_standings_weight = (
            home_difficulty
            .standings
            .weight
        )

        fixture.away_standings_value = (
            away_difficulty
            .standings
            .value
        )

        fixture.away_standings_weight = (
            away_difficulty
            .standings
            .weight
        )

    @classmethod
    def _synchronize_players(
        cls,
        db: Session,
        *,
        sync_run: SyncRun,
        real_players: list[
            RealBiwengerPlayer
        ],
        teams_by_external_id: dict[
            int,
            Team,
        ],
    ) -> tuple[
        dict[int, Player],
        int,
        int,
        int,
    ]:
        players_created = 0
        players_updated = 0
        snapshots_created = 0

        players_by_biwenger_id: dict[
            int,
            Player,
        ] = {}

        for real_player in real_players:
            team = (
                teams_by_external_id.get(
                    real_player.team_id
                )
                if (
                    real_player.team_id
                    is not None
                )
                else None
            )

            team_name = (
                team.name
                if team is not None
                else (
                    real_player.team_name
                    or "Sin equipo"
                )
            )

            team_id = (
                team.id
                if team is not None
                else None
            )

            status_changed_at = (
                cls._timestamp_to_datetime(
                    real_player
                    .status_changed_at
                )
            )

            player = (
                db.query(Player)
                .filter(
                    Player.biwenger_id
                    == real_player.player_id
                )
                .first()
            )

            if player is None:
                player = Player(
                    biwenger_id=(
                        real_player.player_id
                    ),
                    name=real_player.name,
                    team=team_name,
                    team_id=team_id,
                    photo_url=(
                        real_player.photo_url
                    ),
                    position=(
                        real_player.position
                    ),
                    price=real_player.price,
                    fantasy_price=(
                        real_player
                        .fantasy_price
                    ),
                    price_increment=(
                        real_player
                        .price_increment
                    ),
                    points=real_player.points,
                    previous_season_points=(
                        real_player
                        .previous_season_points
                    ),
                    average_points=(
                        real_player
                        .average_points
                    ),
                    matches_played=(
                        real_player
                        .matches_played
                    ),
                    injured=real_player.injured,
                    status=real_player.status,
                    status_info=(
                        real_player.status_info
                    ),
                    status_changed_at=(
                        status_changed_at
                    ),
                )

                db.add(player)
                db.flush()

                players_created += 1

            else:
                player.name = real_player.name
                player.team = team_name
                player.team_id = team_id
                player.photo_url = (
                    real_player.photo_url
                )
                player.position = (
                    real_player.position
                )

                player.price = real_player.price
                player.fantasy_price = (
                    real_player.fantasy_price
                )
                player.price_increment = (
                    real_player.price_increment
                )

                player.points = (
                    real_player.points
                )
                player.previous_season_points = (
                    real_player
                    .previous_season_points
                )
                player.average_points = (
                    real_player.average_points
                )
                player.matches_played = (
                    real_player.matches_played
                )

                player.injured = (
                    real_player.injured
                )
                player.status = (
                    real_player.status
                )
                player.status_info = (
                    real_player.status_info
                )
                player.status_changed_at = (
                    status_changed_at
                )

                players_updated += 1

            snapshot = PlayerSnapshot(
                sync_run_id=sync_run.id,
                player_id=player.id,
                team_id=team_id,
                price=real_player.price,
                fantasy_price=(
                    real_player.fantasy_price
                ),
                price_increment=(
                    real_player.price_increment
                ),
                points=real_player.points,
                previous_season_points=(
                    real_player
                    .previous_season_points
                ),
                average_points=(
                    real_player.average_points
                ),
                matches_played=(
                    real_player.matches_played
                ),
                injured=real_player.injured,
                status=real_player.status,
                status_info=(
                    real_player.status_info
                ),
                status_changed_at=(
                    status_changed_at
                ),
            )

            db.add(snapshot)

            snapshots_created += 1

            players_by_biwenger_id[
                real_player.player_id
            ] = player

        return (
            players_by_biwenger_id,
            players_created,
            players_updated,
            snapshots_created,
        )

    @classmethod
    def _synchronize_squad(
        cls,
        db: Session,
        *,
        league_member: LeagueMember,
        real_squad: list[
            RealBiwengerPlayer
        ],
        players_by_biwenger_id: dict[
            int,
            Player,
        ],
    ) -> tuple[int, int, int]:
        created = 0
        updated = 0
        removed = 0

        current_database_player_ids = {
            player.id
            for real_player in real_squad
            if (
                player := players_by_biwenger_id.get(
                    real_player.player_id
                )
            )
            is not None
        }

        existing_entries = (
            db.query(SquadPlayer)
            .filter(
                SquadPlayer.league_member_id
                == league_member.id
            )
            .all()
        )

        for squad_entry in existing_entries:
            if (
                squad_entry.player_id
                not in current_database_player_ids
            ):
                db.delete(
                    squad_entry
                )
                removed += 1

        db.flush()

        for real_player in real_squad:
            player = (
                players_by_biwenger_id.get(
                    real_player.player_id
                )
            )

            if player is None:
                continue

            squad_entry = (
                db.query(SquadPlayer)
                .filter(
                    SquadPlayer.league_member_id
                    == league_member.id,
                    SquadPlayer.player_id
                    == player.id,
                )
                .first()
            )

            if squad_entry is None:
                squad_entry = SquadPlayer(
                    league_member_id=(
                        league_member.id
                    ),
                    player_id=player.id,
                    purchase_price=(
                        real_player.purchase_price
                    ),
                    purchase_date=(
                        cls._timestamp_to_datetime(
                            real_player.purchase_date
                        )
                    ),
                    current_value=(
                        real_player.price
                    ),
                    sell_price=None,
                    is_captain=False,
                    is_transferable=False,
                )

                db.add(
                    squad_entry
                )
                created += 1

            else:
                squad_entry.current_value = (
                    real_player.price
                )

                if (
                    real_player.purchase_price
                    is not None
                ):
                    squad_entry.purchase_price = (
                        real_player.purchase_price
                    )

                if (
                    real_player.purchase_date
                    is not None
                ):
                    squad_entry.purchase_date = (
                        cls._timestamp_to_datetime(
                            real_player.purchase_date
                        )
                    )

                updated += 1

        db.flush()

        return (
            created,
            updated,
            removed,
        )

    @classmethod
    def _synchronize_market(
        cls,
        db: Session,
        *,
        league: League,
        league_member: LeagueMember,
        real_market: list[
            RealBiwengerPlayer
        ],
        players_by_biwenger_id: dict[
            int,
            Player,
        ],
    ) -> tuple[int, int, int]:
        created = 0
        updated = 0
        expired = 0

        active_market_entry_ids: set[
            int
        ] = set()

        own_transferable_player_ids: set[
            int
        ] = set()

        own_market_players_by_biwenger_id: dict[
            int,
            RealBiwengerPlayer,
        ] = {}

        current_external_member_id = (
            league_member.external_id
        )

        for real_player in real_market:
            player = (
                players_by_biwenger_id.get(
                    real_player.player_id
                )
            )

            if player is None:
                continue

            seller_member = (
                cls._resolve_market_seller(
                    db=db,
                    league=league,
                    current_league_member=(
                        league_member
                    ),
                    owner_external_id=(
                        real_player.owner_id
                    ),
                )
            )

            seller_member_id = (
                seller_member.id
                if seller_member is not None
                else None
            )

            market_entry = None

            if (
                real_player.market_entry_id
                is not None
            ):
                market_entry = (
                    db.query(MarketPlayer)
                    .filter(
                        MarketPlayer.external_id
                        == real_player
                        .market_entry_id
                    )
                    .first()
                )

            if market_entry is None:
                market_entry_query = (
                    db.query(MarketPlayer)
                    .filter(
                        MarketPlayer.league_id
                        == league.id,
                        MarketPlayer.player_id
                        == player.id,
                    )
                )

                if seller_member_id is None:
                    market_entry_query = (
                        market_entry_query.filter(
                            MarketPlayer
                            .seller_member_id
                            .is_(None)
                        )
                    )

                else:
                    market_entry_query = (
                        market_entry_query.filter(
                            MarketPlayer
                            .seller_member_id
                            == seller_member_id
                        )
                    )

                market_entry = (
                    market_entry_query.first()
                )

            listed_at = (
                cls._timestamp_to_datetime(
                    real_player.listed_at
                )
            )

            expires_at = (
                cls._timestamp_to_datetime(
                    real_player.expires_at
                )
            )

            asking_price = (
                real_player.asking_price
                if (
                    real_player.asking_price
                    is not None
                )
                else real_player.price
            )

            if market_entry is None:
                market_entry = MarketPlayer(
                    external_id=(
                        real_player
                        .market_entry_id
                    ),
                    league_id=league.id,
                    player_id=player.id,
                    seller_member_id=(
                        seller_member_id
                    ),
                    asking_price=(
                        asking_price
                    ),
                    status="active",
                    listed_at=(
                        listed_at
                        or datetime.now(
                            timezone.utc
                        )
                    ),
                    expires_at=expires_at,
                )

                db.add(market_entry)
                db.flush()

                created += 1

            else:
                market_entry.external_id = (
                    real_player
                    .market_entry_id
                )
                market_entry.league_id = (
                    league.id
                )
                market_entry.player_id = (
                    player.id
                )
                market_entry.seller_member_id = (
                    seller_member_id
                )
                market_entry.asking_price = (
                    asking_price
                )
                market_entry.status = "active"

                if listed_at is not None:
                    market_entry.listed_at = (
                        listed_at
                    )

                market_entry.expires_at = (
                    expires_at
                )

                updated += 1

            active_market_entry_ids.add(
                market_entry.id
            )

            is_own_listing = (
                real_player.owner_id
                is not None
                and current_external_member_id
                is not None
                and real_player.owner_id
                == current_external_member_id
            )

            if is_own_listing:
                own_transferable_player_ids.add(
                    real_player.player_id
                )

                own_market_players_by_biwenger_id[
                    real_player.player_id
                ] = real_player

        existing_active_entries = (
            db.query(MarketPlayer)
            .filter(
                MarketPlayer.league_id
                == league.id,
                MarketPlayer.status
                == "active",
            )
            .all()
        )

        for market_entry in (
            existing_active_entries
        ):
            if (
                market_entry.id
                not in active_market_entry_ids
            ):
                market_entry.status = (
                    "expired"
                )
                expired += 1

        squad_entries = (
            db.query(SquadPlayer)
            .filter(
                SquadPlayer.league_member_id
                == league_member.id
            )
            .all()
        )

        for squad_entry in squad_entries:
            biwenger_id = (
                squad_entry.player.biwenger_id
            )

            is_transferable = (
                biwenger_id is not None
                and biwenger_id
                in own_transferable_player_ids
            )

            squad_entry.is_transferable = (
                is_transferable
            )

            matching_market_player = (
                own_market_players_by_biwenger_id
                .get(biwenger_id)
                if biwenger_id is not None
                else None
            )

            squad_entry.sell_price = (
                matching_market_player.asking_price
                if (
                    matching_market_player
                    is not None
                )
                else None
            )

        return (
            created,
            updated,
            expired,
        )

    @staticmethod
    def _resolve_market_seller(
        db: Session,
        *,
        league: League,
        current_league_member: LeagueMember,
        owner_external_id: int | None,
    ) -> LeagueMember | None:
        """
        Resuelve el vendedor real de una entrada
        del mercado.

        Devuelve None cuando el jugador pertenece
        al mercado del sistema o cuando el propietario
        rival todavía no está sincronizado.
        """
        if owner_external_id is None:
            return None

        if (
            current_league_member.external_id
            == owner_external_id
        ):
            return current_league_member

        return (
            db.query(LeagueMember)
            .filter(
                LeagueMember.league_id
                == league.id,
                LeagueMember.external_id
                == owner_external_id,
            )
            .first()
        )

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