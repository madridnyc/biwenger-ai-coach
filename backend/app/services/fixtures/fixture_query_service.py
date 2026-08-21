from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models.fixture import Fixture
from app.models.team import Team
from app.schemas.fixture import (
    FixtureListResponse,
    FixtureResponse,
    FixtureTeamResponse,
)


class FixtureQueryService:
    ACTIVE_STATUSES = {
        "pending",
        "scheduled",
        "not_started",
    }

    def get_fixtures(
        self,
        db: Session,
        *,
        competition_id: int | None = None,
        team_id: int | None = None,
        status: str | None = None,
        upcoming_only: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> FixtureListResponse:
        query = (
            db.query(Fixture)
            .options(
                joinedload(Fixture.home_team),
                joinedload(Fixture.away_team),
            )
        )

        if competition_id is not None:
            query = query.filter(
                Fixture.competition_id
                == competition_id
            )

        if team_id is not None:
            query = query.filter(
                or_(
                    Fixture.home_team_id == team_id,
                    Fixture.away_team_id == team_id,
                )
            )

        if status is not None:
            query = query.filter(
                Fixture.status == status
            )

        if upcoming_only:
            now = datetime.now(timezone.utc)

            query = query.filter(
                Fixture.starts_at.is_not(None),
                Fixture.starts_at >= now,
                Fixture.status.in_(
                    self.ACTIVE_STATUSES
                ),
            )

        total = query.count()

        fixtures = (
            query
            .order_by(
                Fixture.starts_at.asc(),
                Fixture.id.asc(),
            )
            .offset(offset)
            .limit(limit)
            .all()
        )

        return FixtureListResponse(
            total=total,
            limit=limit,
            offset=offset,
            fixtures=[
                self._build_fixture_response(
                    fixture
                )
                for fixture in fixtures
            ],
        )

    def get_fixture(
        self,
        db: Session,
        *,
        fixture_id: int,
    ) -> FixtureResponse | None:
        fixture = (
            db.query(Fixture)
            .options(
                joinedload(Fixture.home_team),
                joinedload(Fixture.away_team),
            )
            .filter(
                Fixture.id == fixture_id
            )
            .first()
        )

        if fixture is None:
            return None

        return self._build_fixture_response(
            fixture
        )

    def get_next_fixture_for_team(
        self,
        db: Session,
        *,
        team_id: int,
    ) -> FixtureResponse | None:
        team = db.get(
            Team,
            team_id,
        )

        if team is None:
            return None

        now = datetime.now(timezone.utc)

        fixture = (
            db.query(Fixture)
            .options(
                joinedload(Fixture.home_team),
                joinedload(Fixture.away_team),
            )
            .filter(
                or_(
                    Fixture.home_team_id == team_id,
                    Fixture.away_team_id == team_id,
                ),
                Fixture.starts_at.is_not(None),
                Fixture.starts_at >= now,
                Fixture.status.in_(
                    self.ACTIVE_STATUSES
                ),
            )
            .order_by(
                Fixture.starts_at.asc(),
                Fixture.id.asc(),
            )
            .first()
        )

        if fixture is None:
            return None

        return self._build_fixture_response(
            fixture
        )

    @classmethod
    def _build_fixture_response(
        cls,
        fixture: Fixture,
    ) -> FixtureResponse:
        return FixtureResponse(
            id=fixture.id,
            external_id=fixture.external_id,
            competition_id=fixture.competition_id,
            external_competition_id=(
                fixture.external_competition_id
            ),
            external_round_id=(
                fixture.external_round_id
            ),
            matchday=fixture.matchday,
            starts_at=fixture.starts_at,
            status=fixture.status,
            home=cls._build_home_team(
                fixture
            ),
            away=cls._build_away_team(
                fixture
            ),
            preview=fixture.preview,
            summary=fixture.summary,
        )

    @staticmethod
    def _build_home_team(
        fixture: Fixture,
    ) -> FixtureTeamResponse:
        return FixtureTeamResponse(
            team_id=fixture.home_team.id,
            external_id=(
                fixture.home_team.external_id
            ),
            name=fixture.home_team.name,
            score=fixture.home_score,
            difficulty_rating=(
                fixture.home_difficulty_rating
            ),
            form_value=fixture.home_form_value,
            form_weight=fixture.home_form_weight,
            goal_difference_value=(
                fixture
                .home_goal_difference_value
            ),
            goal_difference_weight=(
                fixture
                .home_goal_difference_weight
            ),
            home_away_value=(
                fixture.home_away_value
            ),
            home_away_weight=(
                fixture.home_away_weight
            ),
            standings_value=(
                fixture.home_standings_value
            ),
            standings_weight=(
                fixture.home_standings_weight
            ),
        )

    @staticmethod
    def _build_away_team(
        fixture: Fixture,
    ) -> FixtureTeamResponse:
        return FixtureTeamResponse(
            team_id=fixture.away_team.id,
            external_id=(
                fixture.away_team.external_id
            ),
            name=fixture.away_team.name,
            score=fixture.away_score,
            difficulty_rating=(
                fixture.away_difficulty_rating
            ),
            form_value=fixture.away_form_value,
            form_weight=fixture.away_form_weight,
            goal_difference_value=(
                fixture
                .away_goal_difference_value
            ),
            goal_difference_weight=(
                fixture
                .away_goal_difference_weight
            ),
            home_away_value=(
                fixture.away_home_away_value
            ),
            home_away_weight=(
                fixture.away_home_away_weight
            ),
            standings_value=(
                fixture.away_standings_value
            ),
            standings_weight=(
                fixture.away_standings_weight
            ),
        )