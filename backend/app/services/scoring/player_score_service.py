from sqlalchemy.orm import Session

from app.models.player import Player
from app.schemas.player_score import (
    PlayerScoreComponentResponse,
    PlayerScoreResponse,
)
from app.services.analytics import (
    PlayerAnalyticsService,
)
from app.services.fixtures import (
    PlayerFixtureContextService,
)
from app.services.scoring.action_classifier import (
    ActionClassifier,
)
from app.services.scoring.calculators import (
    ScoreComponent,
    calculate_form_score,
    calculate_history_score,
    calculate_market_value_score,
    calculate_profitability_score,
    calculate_trend_score,
)
from app.services.scoring.weights import (
    DEFAULT_SCORE_WEIGHTS,
    ScoreWeights,
)


class PlayerScoreService:
    FIXTURE_ADJUSTMENT_FACTOR = 0.10
    MAXIMUM_FIXTURE_BONUS = 5
    MAXIMUM_FIXTURE_PENALTY = -5

    MAXIMUM_STARTING_BONUS = 5
    MAXIMUM_STARTING_PENALTY = -10

    MAXIMUM_MINUTES_BONUS = 3
    MAXIMUM_MINUTES_PENALTY = -5

    PREVIOUS_SEASON_MATCHES_REFERENCE = 38

    POSITION_EXPECTED_MINUTES = {
        "goalkeeper": 90,
        "defender": 82,
        "midfielder": 78,
        "forward": 75,
        "unknown": 70,
    }

    DOUBTFUL_STATUSES = {
        "doubt",
        "doubtful",
        "questionable",
        "duda",
    }

    INJURED_STATUSES = {
        "injured",
        "lesionado",
        "out",
        "unavailable",
        "not_available",
    }

    SUSPENDED_STATUSES = {
        "suspended",
        "suspension",
        "sanctioned",
        "sancionado",
        "not_called",
        "no_convocado",
    }

    def __init__(
        self,
        weights: ScoreWeights = DEFAULT_SCORE_WEIGHTS,
    ) -> None:
        weights.validate()

        self.weights = weights

        self.analytics_service = (
            PlayerAnalyticsService()
        )

        self.fixture_context_service = (
            PlayerFixtureContextService()
        )

    def get_player_score(
        self,
        db: Session,
        player_id: int,
    ) -> PlayerScoreResponse | None:
        analytics = (
            self.analytics_service
            .get_player_analytics(
                db=db,
                player_id=player_id,
            )
        )

        if analytics is None:
            return None

        player = db.get(
            Player,
            player_id,
        )

        if player is None:
            return None

        components = [
            calculate_form_score(
                analytics=analytics,
                maximum=self.weights.form,
            ),
            calculate_profitability_score(
                analytics=analytics,
                maximum=(
                    self.weights.profitability
                ),
            ),
            calculate_trend_score(
                analytics=analytics,
                maximum=self.weights.trend,
            ),
            calculate_market_value_score(
                analytics=analytics,
                maximum=(
                    self.weights.market_value
                ),
            ),
            calculate_history_score(
                analytics=analytics,
                maximum=self.weights.history,
            ),
        ]

        base_score = sum(
            component.score
            for component in components
        )

        fixture_context = (
            self.fixture_context_service
            .get_player_context(
                db=db,
                player_id=player_id,
            )
        )

        fixture_adjustment = 0

        if fixture_context is not None:
            fixture_adjustment = (
                self._calculate_fixture_adjustment(
                    context_score=(
                        fixture_context.context_score
                    ),
                    confidence=(
                        fixture_context.confidence
                    ),
                )
            )

            components.append(
                self._build_fixture_component(
                    adjustment=(
                        fixture_adjustment
                    ),
                    context_score=(
                        fixture_context.context_score
                    ),
                    context_level=(
                        fixture_context.context_level
                    ),
                    opponent_name=(
                        fixture_context.opponent_name
                    ),
                    is_home=(
                        fixture_context.is_home
                    ),
                    confidence=(
                        fixture_context.confidence
                    ),
                )
            )

        score_before_availability = max(
            0,
            min(
                100,
                base_score
                + fixture_adjustment,
            ),
        )

        previous_season_average = (
            self._calculate_previous_season_average(
                player.previous_season_points
            )
        )

        starting_probability = (
            self._calculate_starting_probability(
                score=score_before_availability,
                injured=player.injured,
                status=player.status,
                previous_season_average=(
                    previous_season_average
                ),
            )
        )

        expected_minutes = (
            self._calculate_expected_minutes(
                position=player.position,
                starting_probability=(
                    starting_probability
                ),
                injured=player.injured,
                status=player.status,
            )
        )

        starting_adjustment = (
            self._calculate_starting_adjustment(
                starting_probability
            )
        )

        minutes_adjustment = (
            self._calculate_minutes_adjustment(
                expected_minutes
            )
        )

        components.append(
            self._build_starting_component(
                adjustment=(
                    starting_adjustment
                ),
                starting_probability=(
                    starting_probability
                ),
            )
        )

        components.append(
            self._build_minutes_component(
                adjustment=(
                    minutes_adjustment
                ),
                expected_minutes=(
                    expected_minutes
                ),
                position=player.position,
            )
        )

        score = (
            score_before_availability
            + starting_adjustment
            + minutes_adjustment
        )

        score = max(
            0,
            min(
                100,
                score,
            ),
        )

        confidence = self._calculate_confidence(
            data_confidence=(
                analytics.data_confidence
            ),
            snapshots_count=(
                analytics.snapshots_count
            ),
            data_phase=analytics.data_phase,
            status=analytics.status,
            starting_probability=(
                starting_probability
            ),
            expected_minutes=(
                expected_minutes
            ),
        )

        action = ActionClassifier.classify(
            score
        )

        recommendation_level = (
            ActionClassifier.classify_level(
                score
            )
        )

        return PlayerScoreResponse(
            player_id=analytics.player_id,
            player_name=(
                analytics.player_name
            ),
            score=score,
            grade=self._calculate_grade(
                score
            ),
            confidence=confidence,
            data_phase=analytics.data_phase,
            action=action,
            recommendation_level=(
                recommendation_level
            ),
            components=[
                self._build_component_response(
                    component
                )
                for component in components
            ],
        )

    @classmethod
    def _calculate_fixture_adjustment(
        cls,
        *,
        context_score: int,
        confidence: float,
    ) -> int:
        """
        Convierte el contexto del próximo partido en un
        ajuste pequeño de la puntuación general.

        Un contexto de 50 es neutral. La confianza limita
        el efecto cuando los datos del encuentro todavía
        son incompletos.
        """
        normalized_context_score = max(
            0,
            min(
                100,
                context_score,
            ),
        )

        normalized_confidence = max(
            0.0,
            min(
                1.0,
                confidence,
            ),
        )

        distance_from_neutral = (
            normalized_context_score
            - 50
        )

        raw_adjustment = (
            distance_from_neutral
            * cls.FIXTURE_ADJUSTMENT_FACTOR
            * normalized_confidence
        )

        adjustment = round(
            raw_adjustment
        )

        return max(
            cls.MAXIMUM_FIXTURE_PENALTY,
            min(
                cls.MAXIMUM_FIXTURE_BONUS,
                adjustment,
            ),
        )

    @staticmethod
    def _calculate_previous_season_average(
        previous_season_points: int | None,
    ) -> float:
        if (
            previous_season_points is None
            or previous_season_points <= 0
        ):
            return 0.0

        return round(
            previous_season_points
            / PlayerScoreService
            .PREVIOUS_SEASON_MATCHES_REFERENCE,
            2,
        )

    @classmethod
    def _calculate_starting_probability(
        cls,
        *,
        score: int,
        injured: bool,
        status: str,
        previous_season_average: float,
    ) -> float:
        normalized_status = (
            status.strip().lower()
            if status
            else "ok"
        )

        probability = (
            0.43
            + max(
                0,
                min(
                    100,
                    score,
                ),
            )
            / 210
        )

        if previous_season_average >= 3.5:
            probability += 0.04

        elif previous_season_average >= 2.5:
            probability += 0.02

        if score >= 70:
            probability += 0.04

        if score < 45:
            probability -= 0.10

        if injured:
            probability *= 0.25

        if (
            normalized_status
            in cls.DOUBTFUL_STATUSES
        ):
            probability *= 0.65

        elif (
            normalized_status
            in cls.INJURED_STATUSES
        ):
            probability *= 0.20

        elif (
            normalized_status
            in cls.SUSPENDED_STATUSES
        ):
            probability = 0.0

        return round(
            max(
                0.0,
                min(
                    0.98,
                    probability,
                ),
            ),
            2,
        )

    @classmethod
    def _calculate_expected_minutes(
        cls,
        *,
        position: str,
        starting_probability: float,
        injured: bool,
        status: str,
    ) -> int:
        normalized_status = (
            status.strip().lower()
            if status
            else "ok"
        )

        if (
            normalized_status
            in cls.SUSPENDED_STATUSES
            or normalized_status
            in {
                "out",
                "unavailable",
                "not_available",
            }
        ):
            return 0

        base_minutes = (
            cls.POSITION_EXPECTED_MINUTES.get(
                position,
                cls.POSITION_EXPECTED_MINUTES[
                    "unknown"
                ],
            )
        )

        expected_minutes = round(
            base_minutes
            * starting_probability
        )

        if injured:
            expected_minutes = round(
                expected_minutes
                * 0.40
            )

        return max(
            0,
            min(
                90,
                expected_minutes,
            ),
        )

    @classmethod
    def _calculate_starting_adjustment(
        cls,
        starting_probability: float,
    ) -> int:
        """
        Premia probabilidades altas y penaliza el riesgo
        de suplencia o ausencia.

        El punto neutral se sitúa en el 75 %.
        """
        normalized_probability = max(
            0.0,
            min(
                1.0,
                starting_probability,
            ),
        )

        raw_adjustment = round(
            (
                normalized_probability
                - 0.75
            )
            * 20
        )

        return max(
            cls.MAXIMUM_STARTING_PENALTY,
            min(
                cls.MAXIMUM_STARTING_BONUS,
                raw_adjustment,
            ),
        )

    @classmethod
    def _calculate_minutes_adjustment(
        cls,
        expected_minutes: int,
    ) -> int:
        """
        Añade un ajuste según los minutos que se espera
        que dispute el jugador.

        Aproximadamente 68 minutos se consideran neutros.
        """
        normalized_minutes = max(
            0,
            min(
                90,
                expected_minutes,
            ),
        )

        raw_adjustment = round(
            (
                normalized_minutes
                - 68
            )
            / 9
        )

        return max(
            cls.MAXIMUM_MINUTES_PENALTY,
            min(
                cls.MAXIMUM_MINUTES_BONUS,
                raw_adjustment,
            ),
        )

    @staticmethod
    def _build_fixture_component(
        *,
        adjustment: int,
        context_score: int,
        context_level: str,
        opponent_name: str,
        is_home: bool,
        confidence: float,
    ) -> ScoreComponent:
        location = (
            "como local"
            if is_home
            else "como visitante"
        )

        level_labels = {
            "very_favorable": (
                "muy favorable"
            ),
            "favorable": "favorable",
            "balanced": "equilibrado",
            "difficult": "exigente",
            "very_difficult": (
                "muy complicado"
            ),
            "unknown": "desconocido",
        }

        level_label = (
            level_labels.get(
                context_level,
                context_level,
            )
        )

        if adjustment > 0:
            impact_text = (
                f"El contexto añade "
                f"{adjustment} punto(s) "
                f"a la valoración."
            )

        elif adjustment < 0:
            impact_text = (
                f"El contexto resta "
                f"{abs(adjustment)} "
                f"punto(s) a la valoración."
            )

        else:
            impact_text = (
                "El próximo partido no "
                "modifica la valoración "
                "general."
            )

        reason = (
            f"Próximo partido {location} "
            f"contra {opponent_name}. "
            f"Contexto {level_label}: "
            f"{context_score}/100. "
            f"{impact_text} "
            f"Confianza del contexto: "
            f"{round(confidence * 100)} %."
        )

        return ScoreComponent(
            name="fixture_context",
            score=adjustment,
            maximum=(
                PlayerScoreService
                .MAXIMUM_FIXTURE_BONUS
            ),
            reason=reason,
        )

    @staticmethod
    def _build_starting_component(
        *,
        adjustment: int,
        starting_probability: float,
    ) -> ScoreComponent:
        percentage = round(
            starting_probability * 100
        )

        if adjustment > 0:
            impact_text = (
                f"Añade {adjustment} "
                f"punto(s) a la valoración."
            )

        elif adjustment < 0:
            impact_text = (
                f"Resta {abs(adjustment)} "
                f"punto(s) a la valoración."
            )

        else:
            impact_text = (
                "No modifica la valoración."
            )

        return ScoreComponent(
            name="starting_probability",
            score=adjustment,
            maximum=(
                PlayerScoreService
                .MAXIMUM_STARTING_BONUS
            ),
            reason=(
                "Probabilidad estimada de "
                f"titularidad: {percentage} %. "
                f"{impact_text}"
            ),
        )

    @staticmethod
    def _build_minutes_component(
        *,
        adjustment: int,
        expected_minutes: int,
        position: str,
    ) -> ScoreComponent:
        if adjustment > 0:
            impact_text = (
                f"Añade {adjustment} "
                f"punto(s) a la valoración."
            )

        elif adjustment < 0:
            impact_text = (
                f"Resta {abs(adjustment)} "
                f"punto(s) a la valoración."
            )

        else:
            impact_text = (
                "No modifica la valoración."
            )

        return ScoreComponent(
            name="expected_minutes",
            score=adjustment,
            maximum=(
                PlayerScoreService
                .MAXIMUM_MINUTES_BONUS
            ),
            reason=(
                "Minutos previstos: "
                f"{expected_minutes}. "
                f"Posición: {position}. "
                f"{impact_text}"
            ),
        )

    @staticmethod
    def _calculate_confidence(
        *,
        data_confidence: float,
        snapshots_count: int,
        data_phase: str,
        status: str,
        starting_probability: float,
        expected_minutes: int,
    ) -> float:
        """
        Calcula la confianza final combinando la calidad
        de los datos, el histórico disponible, la fase
        de temporada y la disponibilidad esperada.
        """
        normalized_data_confidence = max(
            0.0,
            min(
                data_confidence,
                1.0,
            ),
        )

        history_confidence = min(
            snapshots_count / 20,
            1.0,
        )

        phase_confidence = {
            "preseason": 0.50,
            "early_season": 0.65,
            "transition": 0.82,
            "current_season": 1.0,
        }.get(
            data_phase,
            0.45,
        )

        status_confidence = (
            PlayerScoreService
            ._calculate_status_confidence(
                status
            )
        )

        normalized_starting_probability = max(
            0.0,
            min(
                starting_probability,
                1.0,
            ),
        )

        normalized_expected_minutes = max(
            0.0,
            min(
                expected_minutes / 90,
                1.0,
            ),
        )

        confidence = (
            normalized_data_confidence
            * 0.40
            + history_confidence
            * 0.20
            + phase_confidence
            * 0.12
            + status_confidence
            * 0.10
            + normalized_starting_probability
            * 0.10
            + normalized_expected_minutes
            * 0.08
        )

        return round(
            max(
                0.0,
                min(
                    confidence,
                    1.0,
                ),
            ),
            2,
        )

    @staticmethod
    def _calculate_status_confidence(
        status: str,
    ) -> float:
        normalized_status = (
            status.strip().lower()
            if status
            else "ok"
        )

        if normalized_status in {
            "",
            "ok",
            "fit",
            "active",
            "available",
        }:
            return 1.0

        if normalized_status in {
            "doubt",
            "doubtful",
            "questionable",
            "duda",
        }:
            return 0.65

        if normalized_status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
            "not_available",
        }:
            return 0.45

        if normalized_status in {
            "suspended",
            "suspension",
            "sanctioned",
            "sancionado",
            "not_called",
            "no_convocado",
        }:
            return 0.75

        return 0.60

    @staticmethod
    def _calculate_grade(
        score: int,
    ) -> str:
        if score >= 90:
            return "A+"

        if score >= 80:
            return "A"

        if score >= 70:
            return "B"

        if score >= 60:
            return "C"

        if score >= 50:
            return "D"

        return "E"

    @staticmethod
    def _build_component_response(
        component: ScoreComponent,
    ) -> PlayerScoreComponentResponse:
        return PlayerScoreComponentResponse(
            name=component.name,
            score=component.score,
            maximum=component.maximum,
            reason=component.reason,
        )