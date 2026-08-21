from __future__ import annotations

from sqlalchemy.orm import Session

from app.schemas.coach_plan import (
    GoalscorerCandidate,
)
from app.schemas.lineup_selection import (
    LineupSelectionPlayer,
)
from app.services.analytics import (
    PlayerAnalyticsService,
)
from app.services.player_role import (
    PlayerRoleService,
)
from app.services.prediction import (
    PlayerPredictionService,
)


class GoalscorerSelector:
    """
    Selecciona al jugador con mejor perfil goleador
    dentro del once recomendado.

    Si existen delanteros titulares, la selección se limita
    a ellos. Si no hay delanteros, se consideran todos los
    jugadores de campo.

    La valoración combina la predicción del próximo partido
    con el perfil ofensivo estimado del jugador.
    """

    NEXT_FIXTURE_POINTS_WEIGHT = 0.25
    GOAL_PROBABILITY_WEIGHT = 0.25
    ATTACK_RATING_WEIGHT = 0.15
    RELIABILITY_WEIGHT = 0.10
    ROTATION_SAFETY_WEIGHT = 0.10
    PLAYER_SCORE_WEIGHT = 0.05
    STARTING_PROBABILITY_WEIGHT = 0.05
    EXPECTED_MINUTES_WEIGHT = 0.05

    MAX_NEXT_FIXTURE_POINTS = 8
    MAX_EXPECTED_MINUTES = 90

    GOAL_PROBABILITY_MAXIMUMS = {
        "goalkeeper": 0.02,
        "defender": 0.15,
        "midfielder": 0.28,
        "forward": 0.48,
        "unknown": 0.20,
    }

    FIXTURE_CONTEXT_LABELS = {
        "very_favorable": "muy favorable",
        "favorable": "favorable",
        "balanced": "equilibrado",
        "difficult": "exigente",
        "very_difficult": "muy complicado",
        "unknown": "desconocido",
    }

    def __init__(self) -> None:
        self.analytics_service = (
            PlayerAnalyticsService()
        )

        self.prediction_service = (
            PlayerPredictionService()
        )

        self.player_role_service = (
            PlayerRoleService()
        )

    def select_goalscorer(
        self,
        db: Session,
        *,
        starting_lineup: list[
            LineupSelectionPlayer
        ],
    ) -> GoalscorerCandidate | None:
        if not starting_lineup:
            return None

        forwards = [
            player
            for player in starting_lineup
            if player.position == "forward"
        ]

        candidates_source = (
            forwards
            if forwards
            else [
                player
                for player in starting_lineup
                if (
                    player.position
                    != "goalkeeper"
                )
            ]
        )

        candidates: list[
            GoalscorerCandidate
        ] = []

        for selected_player in (
            candidates_source
        ):
            analytics = (
                self.analytics_service
                .get_player_analytics(
                    db=db,
                    player_id=(
                        selected_player.player_id
                    ),
                )
            )

            prediction = (
                self.prediction_service
                .predict_player(
                    db=db,
                    player_id=(
                        selected_player.player_id
                    ),
                )
            )

            role_profile = (
                self.player_role_service
                .get_player_role(
                    db=db,
                    player_id=(
                        selected_player.player_id
                    ),
                )
            )

            if (
                analytics is None
                or prediction is None
                or role_profile is None
            ):
                continue

            goalscorer_score = (
                self._calculate_score(
                    position=(
                        selected_player.position
                    ),
                    player_score=(
                        selected_player.score
                    ),
                    next_fixture_points=(
                        prediction.next_fixture_points
                    ),
                    expected_minutes=(
                        prediction.expected_minutes
                    ),
                    starting_probability=(
                        prediction
                        .starting_probability
                    ),
                    goal_probability=(
                        role_profile.goal_probability
                    ),
                    attack_rating=(
                        role_profile.attack_rating
                    ),
                    reliability_rating=(
                        role_profile
                        .reliability_rating
                    ),
                    rotation_risk=(
                        role_profile.rotation_risk
                    ),
                )
            )

            candidates.append(
                GoalscorerCandidate(
                    squad_player_id=(
                        selected_player
                        .squad_player_id
                    ),
                    player_id=(
                        selected_player.player_id
                    ),
                    player_name=(
                        selected_player.player_name
                    ),
                    position=(
                        selected_player.position
                    ),
                    photo_url=(
                        selected_player.photo_url
                    ),
                    team_name=(
                        selected_player.team_name
                    ),
                    team_logo_url=(
                        selected_player.team_logo_url
                    ),
                    goalscorer_score=(
                        goalscorer_score
                    ),
                    player_score=(
                        selected_player.score
                    ),
                    predicted_points=(
                        prediction.predicted_points
                    ),
                    next_fixture_points=(
                        prediction.next_fixture_points
                    ),
                    current_average_points=(
                        analytics
                        .current_average_points
                    ),
                    prediction_confidence=(
                        prediction.confidence
                    ),
                    expected_minutes=(
                        prediction.expected_minutes
                    ),
                    starting_probability=(
                        prediction
                        .starting_probability
                    ),
                    fixture_context_score=(
                        prediction
                        .fixture_context_score
                    ),
                    fixture_context_level=(
                        prediction
                        .fixture_context_level
                    ),
                    fixture_adjustment=(
                        prediction.fixture_adjustment
                    ),
                    opponent_name=(
                        prediction.opponent_name
                    ),
                    is_home=(
                        prediction.is_home
                    ),
                    reasons=self._build_reasons(
                        position=(
                            selected_player.position
                        ),
                        role_name=(
                            role_profile
                            .primary_role_name
                        ),
                        player_score=(
                            selected_player.score
                        ),
                        next_fixture_points=(
                            prediction
                            .next_fixture_points
                        ),
                        current_average_points=(
                            analytics
                            .current_average_points
                        ),
                        prediction_confidence=(
                            prediction.confidence
                        ),
                        expected_minutes=(
                            prediction
                            .expected_minutes
                        ),
                        starting_probability=(
                            prediction
                            .starting_probability
                        ),
                        goal_probability=(
                            role_profile
                            .goal_probability
                        ),
                        attack_rating=(
                            role_profile.attack_rating
                        ),
                        reliability_rating=(
                            role_profile
                            .reliability_rating
                        ),
                        rotation_risk=(
                            role_profile.rotation_risk
                        ),
                        fixture_context_score=(
                            prediction
                            .fixture_context_score
                        ),
                        fixture_context_level=(
                            prediction
                            .fixture_context_level
                        ),
                        fixture_adjustment=(
                            prediction
                            .fixture_adjustment
                        ),
                        opponent_name=(
                            prediction.opponent_name
                        ),
                        is_home=(
                            prediction.is_home
                        ),
                    ),
                )
            )

        candidates.sort(
            key=lambda candidate: (
                -candidate.goalscorer_score,
                -candidate.next_fixture_points,
                -candidate.starting_probability,
                -candidate.expected_minutes,
                -candidate.player_score,
                candidate.player_name.lower(),
            )
        )

        return (
            candidates[0]
            if candidates
            else None
        )

    def _calculate_score(
        self,
        *,
        position: str,
        player_score: int,
        next_fixture_points: int,
        expected_minutes: int,
        starting_probability: float,
        goal_probability: float,
        attack_rating: int,
        reliability_rating: int,
        rotation_risk: float,
    ) -> float:
        normalized_prediction = (
            self._normalize(
                value=next_fixture_points,
                maximum=(
                    self.MAX_NEXT_FIXTURE_POINTS
                ),
            )
        )

        maximum_goal_probability = (
            self.GOAL_PROBABILITY_MAXIMUMS.get(
                position,
                self.GOAL_PROBABILITY_MAXIMUMS[
                    "unknown"
                ],
            )
        )

        normalized_goal_probability = (
            self._normalize(
                value=goal_probability,
                maximum=(
                    maximum_goal_probability
                ),
            )
        )

        normalized_attack_rating = (
            self._normalize(
                value=attack_rating,
                maximum=100,
            )
        )

        normalized_reliability = (
            self._normalize(
                value=reliability_rating,
                maximum=100,
            )
        )

        normalized_rotation_risk = (
            max(
                0.0,
                min(
                    1.0,
                    rotation_risk,
                ),
            )
        )

        rotation_safety = (
            1.0
            - normalized_rotation_risk
        ) * 100

        normalized_player_score = (
            self._normalize(
                value=player_score,
                maximum=100,
            )
        )

        normalized_starting_probability = (
            max(
                0.0,
                min(
                    1.0,
                    starting_probability,
                ),
            )
            * 100
        )

        normalized_minutes = (
            self._normalize(
                value=expected_minutes,
                maximum=(
                    self.MAX_EXPECTED_MINUTES
                ),
            )
        )

        score = (
            normalized_prediction
            * self.NEXT_FIXTURE_POINTS_WEIGHT
            + normalized_goal_probability
            * self.GOAL_PROBABILITY_WEIGHT
            + normalized_attack_rating
            * self.ATTACK_RATING_WEIGHT
            + normalized_reliability
            * self.RELIABILITY_WEIGHT
            + rotation_safety
            * self.ROTATION_SAFETY_WEIGHT
            + normalized_player_score
            * self.PLAYER_SCORE_WEIGHT
            + normalized_starting_probability
            * self.STARTING_PROBABILITY_WEIGHT
            + normalized_minutes
            * self.EXPECTED_MINUTES_WEIGHT
        )

        return round(
            max(
                0.0,
                min(
                    100.0,
                    score,
                ),
            ),
            2,
        )

    @staticmethod
    def _normalize(
        *,
        value: int | float,
        maximum: int | float,
    ) -> float:
        if maximum <= 0:
            return 0.0

        return min(
            max(
                value
                / maximum
                * 100,
                0.0,
            ),
            100.0,
        )

    @classmethod
    def _build_reasons(
        cls,
        *,
        position: str,
        role_name: str,
        player_score: int,
        next_fixture_points: int,
        current_average_points: float,
        prediction_confidence: float,
        expected_minutes: int,
        starting_probability: float,
        goal_probability: float,
        attack_rating: int,
        reliability_rating: int,
        rotation_risk: float,
        fixture_context_score: int | None,
        fixture_context_level: str | None,
        fixture_adjustment: float,
        opponent_name: str | None,
        is_home: bool | None,
    ) -> list[str]:
        reasons: list[str] = []

        reasons.append(
            f"Su perfil estimado es "
            f"{role_name.lower()}."
        )

        if position == "forward":
            reasons.append(
                "Ocupa una posición ofensiva dentro "
                "del once titular."
            )

        elif position == "midfielder":
            reasons.append(
                "Actúa en el centro del campo y puede "
                "participar en acciones ofensivas."
            )

        goal_percentage = round(
            goal_probability * 100
        )

        if goal_probability >= 0.30:
            reasons.append(
                "Presenta una probabilidad alta de gol: "
                f"{goal_percentage} %."
            )

        elif goal_probability >= 0.18:
            reasons.append(
                "Presenta una probabilidad moderada de gol: "
                f"{goal_percentage} %."
            )

        else:
            reasons.append(
                "Su probabilidad estimada de gol es del "
                f"{goal_percentage} %."
            )

        if attack_rating >= 75:
            reasons.append(
                "Su valoración ofensiva es muy alta: "
                f"{attack_rating}/100."
            )

        elif attack_rating >= 60:
            reasons.append(
                "Dispone de una valoración ofensiva "
                f"positiva: {attack_rating}/100."
            )

        if reliability_rating >= 75:
            reasons.append(
                "Presenta una fiabilidad alta: "
                f"{reliability_rating}/100."
            )

        elif reliability_rating < 55:
            reasons.append(
                "Su fiabilidad actual es limitada: "
                f"{reliability_rating}/100."
            )

        rotation_percentage = round(
            rotation_risk * 100
        )

        if rotation_risk <= 0.20:
            reasons.append(
                "Su riesgo estimado de rotación es bajo: "
                f"{rotation_percentage} %."
            )

        elif rotation_risk >= 0.45:
            reasons.append(
                "Su riesgo estimado de rotación es elevado: "
                f"{rotation_percentage} %."
            )

        if next_fixture_points >= 7:
            reasons.append(
                "Tiene una previsión de puntos muy alta "
                "para el próximo encuentro."
            )

        elif next_fixture_points >= 5:
            reasons.append(
                "Tiene una previsión de puntos favorable "
                "para el próximo encuentro."
            )

        elif next_fixture_points <= 2:
            reasons.append(
                "La previsión de puntos del próximo "
                "encuentro es limitada."
            )

        if starting_probability >= 0.85:
            reasons.append(
                "Presenta una probabilidad muy alta "
                "de ser titular."
            )

        elif starting_probability >= 0.75:
            reasons.append(
                "Presenta una probabilidad alta "
                "de ser titular."
            )

        if expected_minutes >= 75:
            reasons.append(
                "Se espera que dispute una parte muy "
                "amplia del encuentro."
            )

        elif expected_minutes >= 60:
            reasons.append(
                "Tiene una previsión favorable "
                "de minutos."
            )

        if player_score >= 80:
            reasons.append(
                "Su valoración general es excelente."
            )

        elif player_score >= 70:
            reasons.append(
                "Su valoración general es alta."
            )

        if current_average_points >= 7:
            reasons.append(
                "Mantiene una media histórica de puntos "
                "muy alta."
            )

        elif current_average_points >= 5:
            reasons.append(
                "Mantiene una media histórica positiva."
            )

        if (
            fixture_context_score is not None
            and opponent_name is not None
        ):
            location = (
                "como local"
                if is_home
                else "como visitante"
            )

            context_label = (
                cls.FIXTURE_CONTEXT_LABELS.get(
                    fixture_context_level
                    or "unknown",
                    fixture_context_level
                    or "desconocido",
                )
            )

            reasons.append(
                f"Juega {location} contra "
                f"{opponent_name}, con un contexto "
                f"{context_label} de "
                f"{fixture_context_score}/100."
            )

        if fixture_adjustment >= 1.0:
            reasons.append(
                "El contexto del rival mejora "
                "claramente su predicción."
            )

        elif fixture_adjustment <= -1.0:
            reasons.append(
                "El próximo rival reduce su expectativa "
                "de rendimiento."
            )

        if prediction_confidence >= 0.75:
            reasons.append(
                "La predicción dispone de una "
                "confianza alta."
            )

        elif prediction_confidence < 0.30:
            reasons.append(
                "La predicción todavía tiene una "
                "confianza muy limitada."
            )

        return reasons