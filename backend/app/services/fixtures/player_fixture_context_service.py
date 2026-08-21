from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models.fixture import Fixture
from app.models.player import Player
from app.schemas.fixture_context import (
    FixtureContextLevel,
    FixtureContextMetric,
    PlayerFixtureContextResponse,
)


class PlayerFixtureContextService:
    ACTIVE_STATUSES = {
        "pending",
        "scheduled",
        "not_started",
    }

    METRIC_LABELS = {
        "form": "forma reciente",
        "goal_difference": "diferencia de goles",
        "home_away": (
            "rendimiento como local o visitante"
        ),
        "standings": (
            "posición y rendimiento competitivo"
        ),
    }

    def get_player_context(
        self,
        db: Session,
        *,
        player_id: int,
    ) -> PlayerFixtureContextResponse | None:
        player = db.get(
            Player,
            player_id,
        )

        if player is None:
            return None

        if player.team_id is None:
            return None

        fixture = self._get_next_fixture(
            db=db,
            team_id=player.team_id,
        )

        if fixture is None:
            return None

        is_home = (
            fixture.home_team_id
            == player.team_id
        )

        if is_home:
            team = fixture.home_team
            opponent = fixture.away_team

            team_rating = (
                fixture.home_difficulty_rating
            )

            opponent_rating = (
                fixture.away_difficulty_rating
            )

            metrics = [
                self._build_metric(
                    name="form",
                    team_value=(
                        fixture.home_form_value
                    ),
                    opponent_value=(
                        fixture.away_form_value
                    ),
                ),
                self._build_metric(
                    name="goal_difference",
                    team_value=(
                        fixture
                        .home_goal_difference_value
                    ),
                    opponent_value=(
                        fixture
                        .away_goal_difference_value
                    ),
                ),
                self._build_metric(
                    name="home_away",
                    team_value=(
                        fixture.home_away_value
                    ),
                    opponent_value=(
                        fixture
                        .away_home_away_value
                    ),
                ),
                self._build_metric(
                    name="standings",
                    team_value=(
                        fixture
                        .home_standings_value
                    ),
                    opponent_value=(
                        fixture
                        .away_standings_value
                    ),
                ),
            ]

        else:
            team = fixture.away_team
            opponent = fixture.home_team

            team_rating = (
                fixture.away_difficulty_rating
            )

            opponent_rating = (
                fixture.home_difficulty_rating
            )

            metrics = [
                self._build_metric(
                    name="form",
                    team_value=(
                        fixture.away_form_value
                    ),
                    opponent_value=(
                        fixture.home_form_value
                    ),
                ),
                self._build_metric(
                    name="goal_difference",
                    team_value=(
                        fixture
                        .away_goal_difference_value
                    ),
                    opponent_value=(
                        fixture
                        .home_goal_difference_value
                    ),
                ),
                self._build_metric(
                    name="home_away",
                    team_value=(
                        fixture
                        .away_home_away_value
                    ),
                    opponent_value=(
                        fixture.home_away_value
                    ),
                ),
                self._build_metric(
                    name="standings",
                    team_value=(
                        fixture
                        .away_standings_value
                    ),
                    opponent_value=(
                        fixture
                        .home_standings_value
                    ),
                ),
            ]

        rating_difference = (
            team_rating
            - opponent_rating
        )

        context_score = self._calculate_context_score(
            team_rating=team_rating,
            opponent_rating=opponent_rating,
            is_home=is_home,
            metrics=metrics,
        )

        context_level = self._classify_context(
            context_score
        )

        confidence = self._calculate_confidence(
            fixture=fixture,
            metrics=metrics,
        )

        return PlayerFixtureContextResponse(
            player_id=player.id,
            player_name=player.name,
            position=player.position,
            team_id=team.id,
            team_name=team.name,
            fixture_id=fixture.id,
            external_fixture_id=(
                fixture.external_id
            ),
            opponent_id=opponent.id,
            opponent_name=opponent.name,
            is_home=is_home,
            starts_at=fixture.starts_at,
            status=fixture.status,
            external_round_id=(
                fixture.external_round_id
            ),
            matchday=fixture.matchday,
            team_rating=team_rating,
            opponent_rating=opponent_rating,
            rating_difference=(
                rating_difference
            ),
            context_score=context_score,
            context_level=context_level,
            confidence=confidence,
            metrics=metrics,
            reasons=self._build_reasons(
                team_name=team.name,
                opponent_name=opponent.name,
                is_home=is_home,
                context_level=context_level,
                rating_difference=(
                    rating_difference
                ),
                metrics=metrics,
            ),
            warnings=self._build_warnings(
                fixture
            ),
        )

    def _get_next_fixture(
        self,
        *,
        db: Session,
        team_id: int,
    ) -> Fixture | None:
        now = datetime.now(
            timezone.utc
        )

        return (
            db.query(Fixture)
            .options(
                joinedload(
                    Fixture.home_team
                ),
                joinedload(
                    Fixture.away_team
                ),
            )
            .filter(
                or_(
                    Fixture.home_team_id
                    == team_id,
                    Fixture.away_team_id
                    == team_id,
                ),
                Fixture.starts_at.is_not(
                    None
                ),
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

    @staticmethod
    def _build_metric(
        *,
        name: str,
        team_value: int,
        opponent_value: int,
    ) -> FixtureContextMetric:
        return FixtureContextMetric(
            name=name,
            team_value=team_value,
            opponent_value=opponent_value,
            difference=(
                team_value
                - opponent_value
            ),
        )

    @staticmethod
    def _calculate_context_score(
        *,
        team_rating: int,
        opponent_rating: int,
        is_home: bool,
        metrics: list[FixtureContextMetric],
    ) -> int:
        rating_difference = (
            team_rating
            - opponent_rating
        )

        metric_difference = (
            sum(
                metric.difference
                for metric in metrics
            )
            / len(metrics)
            if metrics
            else 0.0
        )

        home_bonus = (
            5.0
            if is_home
            else -2.0
        )

        raw_score = (
            50.0
            + rating_difference * 0.55
            + metric_difference * 0.20
            + home_bonus
        )

        return round(
            max(
                0.0,
                min(
                    100.0,
                    raw_score,
                ),
            )
        )

    @staticmethod
    def _classify_context(
        context_score: int,
    ) -> FixtureContextLevel:
        if context_score >= 75:
            return "very_favorable"

        if context_score >= 60:
            return "favorable"

        if context_score >= 41:
            return "balanced"

        if context_score >= 25:
            return "difficult"

        return "very_difficult"

    @staticmethod
    def _calculate_confidence(
        *,
        fixture: Fixture,
        metrics: list[FixtureContextMetric],
    ) -> float:
        confidence = 0.40

        if fixture.starts_at is not None:
            confidence += 0.10

        if fixture.external_round_id is not None:
            confidence += 0.10

        if fixture.matchday is not None:
            confidence += 0.10

        if fixture.status in {
            "pending",
            "scheduled",
            "not_started",
        }:
            confidence += 0.10

        complete_metrics = sum(
            1
            for metric in metrics
            if (
                metric.team_value != 0
                or metric.opponent_value != 0
            )
        )

        metric_confidence = (
            complete_metrics
            / 4
            * 0.15
        )

        confidence += metric_confidence

        if fixture.preview:
            confidence += 0.025

        if fixture.summary:
            confidence += 0.025

        maximum_confidence = (
            0.95
            if fixture.matchday is not None
            else 0.80
        )

        return round(
            max(
                0.0,
                min(
                    maximum_confidence,
                    confidence,
                ),
            ),
            2,
        )

    @classmethod
    def _build_reasons(
        cls,
        *,
        team_name: str,
        opponent_name: str,
        is_home: bool,
        context_level: FixtureContextLevel,
        rating_difference: int,
        metrics: list[FixtureContextMetric],
    ) -> list[str]:
        reasons = [
            (
                f"{team_name} juega como local "
                f"contra {opponent_name}."
                if is_home
                else (
                    f"{team_name} juega como visitante "
                    f"contra {opponent_name}."
                )
            )
        ]

        level_messages = {
            "very_favorable": (
                "El contexto global del partido "
                "es muy favorable."
            ),
            "favorable": (
                "El contexto global del partido "
                "es favorable."
            ),
            "balanced": (
                "El encuentro presenta un contexto "
                "equilibrado."
            ),
            "difficult": (
                "El contexto del próximo partido "
                "es exigente."
            ),
            "very_difficult": (
                "El próximo partido presenta un "
                "contexto muy complicado."
            ),
            "unknown": (
                "No existen datos suficientes para "
                "valorar el encuentro."
            ),
        }

        reasons.append(
            level_messages[
                context_level
            ]
        )

        if rating_difference >= 10:
            reasons.append(
                "La valoración contextual del equipo "
                "es claramente superior a la del rival."
            )

        elif rating_difference <= -10:
            reasons.append(
                "La valoración contextual del rival "
                "es claramente superior."
            )

        strongest_metric = max(
            metrics,
            key=lambda metric: (
                metric.difference
            ),
            default=None,
        )

        weakest_metric = min(
            metrics,
            key=lambda metric: (
                metric.difference
            ),
            default=None,
        )

        if (
            strongest_metric is not None
            and strongest_metric.difference >= 15
        ):
            strongest_label = (
                cls.METRIC_LABELS.get(
                    strongest_metric.name,
                    strongest_metric.name,
                )
            )

            reasons.append(
                "La principal ventaja está en "
                f"{strongest_label}."
            )

        if (
            weakest_metric is not None
            and weakest_metric.difference <= -15
        ):
            weakest_label = (
                cls.METRIC_LABELS.get(
                    weakest_metric.name,
                    weakest_metric.name,
                )
            )

            reasons.append(
                "La principal desventaja está en "
                f"{weakest_label}."
            )

        return reasons

    @staticmethod
    def _build_warnings(
        fixture: Fixture,
    ) -> list[str]:
        warnings: list[str] = []

        if fixture.matchday is None:
            warnings.append(
                "Biwenger no ha proporcionado todavía "
                "el número visible de jornada."
            )

        if fixture.starts_at is None:
            warnings.append(
                "El encuentro no tiene una fecha "
                "confirmada."
            )

        if fixture.preview is None:
            warnings.append(
                "Todavía no existe una previa detallada "
                "del encuentro."
            )

        return warnings