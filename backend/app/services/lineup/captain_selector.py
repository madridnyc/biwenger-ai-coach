from sqlalchemy.orm import Session

from app.models.league_member import LeagueMember
from app.schemas.captain_selection import (
    CaptainCandidate,
    CaptainSelectionResponse,
)
from app.services.analytics import (
    PlayerAnalyticsService,
)
from app.services.lineup.formation_optimizer import (
    FormationOptimizer,
)
from app.services.prediction import (
    PlayerPredictionService,
)


class CaptainSelector:
    """
    Selecciona al capitán entre los jugadores del once titular.

    La elección prioriza el rendimiento esperado para el
    próximo partido, la probabilidad de titularidad y la
    disponibilidad estimada.
    """

    PLAYER_SCORE_WEIGHT = 0.30
    NEXT_FIXTURE_POINTS_WEIGHT = 0.35
    STARTING_PROBABILITY_WEIGHT = 0.20
    EXPECTED_MINUTES_WEIGHT = 0.10
    FIXTURE_CONTEXT_WEIGHT = 0.05

    # Aunque el motor admite hasta 15 puntos, en una jornada
    # normal el rango útil suele estar aproximadamente entre
    # 0 y 8. Usar 8 evita comprimir demasiado las diferencias.
    MAX_NEXT_FIXTURE_POINTS = 8
    MAX_EXPECTED_MINUTES = 90

    def __init__(self) -> None:
        self.formation_optimizer = (
            FormationOptimizer()
        )

        self.prediction_service = (
            PlayerPredictionService()
        )

        self.analytics_service = (
            PlayerAnalyticsService()
        )

    def select_captain(
        self,
        db: Session,
        *,
        league_member_id: int,
        exclude_injured: bool = True,
        alternatives_limit: int = 3,
    ) -> CaptainSelectionResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        formation_result = (
            self.formation_optimizer.optimize(
                db=db,
                league_member_id=league_member_id,
                exclude_injured=exclude_injured,
            )
        )

        if formation_result is None:
            return None

        candidates: list[
            CaptainCandidate
        ] = []

        for selected_player in (
            formation_result.starting_lineup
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

            if (
                analytics is None
                or prediction is None
            ):
                continue

            captain_score = (
                self._calculate_captain_score(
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
                        prediction.starting_probability
                    ),
                    fixture_context_score=(
                        prediction.fixture_context_score
                    ),
                )
            )

            candidates.append(
                CaptainCandidate(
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
                    captain_score=(
                        captain_score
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
                -candidate.captain_score,
                -candidate.next_fixture_points,
                -candidate.starting_probability,
                -candidate.expected_minutes,
                -candidate.player_score,
                -(
                    candidate.fixture_context_score
                    if (
                        candidate.fixture_context_score
                        is not None
                    )
                    else 50
                ),
                candidate.player_name.lower(),
            )
        )

        captain = (
            candidates[0]
            if candidates
            else None
        )

        alternatives = (
            candidates[
                1 : alternatives_limit + 1
            ]
            if captain is not None
            else []
        )

        return CaptainSelectionResponse(
            league_member_id=(
                league_member.id
            ),
            formation=(
                formation_result
                .selected_formation
            ),
            candidates_count=(
                len(candidates)
            ),
            captain=captain,
            alternatives=alternatives,
        )

    def _calculate_captain_score(
        self,
        *,
        player_score: int,
        next_fixture_points: int,
        expected_minutes: int,
        starting_probability: float,
        fixture_context_score: int | None,
    ) -> float:
        normalized_player_score = (
            self._normalize(
                value=player_score,
                maximum=100,
            )
        )

        normalized_prediction = (
            self._normalize(
                value=next_fixture_points,
                maximum=(
                    self.MAX_NEXT_FIXTURE_POINTS
                ),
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

        normalized_fixture_context = (
            max(
                0,
                min(
                    100,
                    fixture_context_score,
                ),
            )
            if fixture_context_score is not None
            else 50
        )

        captain_score = (
            normalized_player_score
            * self.PLAYER_SCORE_WEIGHT
            + normalized_prediction
            * self.NEXT_FIXTURE_POINTS_WEIGHT
            + normalized_starting_probability
            * self.STARTING_PROBABILITY_WEIGHT
            + normalized_minutes
            * self.EXPECTED_MINUTES_WEIGHT
            + normalized_fixture_context
            * self.FIXTURE_CONTEXT_WEIGHT
        )

        return round(
            max(
                0.0,
                min(
                    100.0,
                    captain_score,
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

    @staticmethod
    def _build_reasons(
        *,
        player_score: int,
        next_fixture_points: int,
        current_average_points: float,
        prediction_confidence: float,
        expected_minutes: int,
        starting_probability: float,
        fixture_context_score: int | None,
        fixture_context_level: str | None,
        fixture_adjustment: float,
        opponent_name: str | None,
        is_home: bool | None,
    ) -> list[str]:
        reasons: list[str] = []

        if next_fixture_points >= 7:
            reasons.append(
                "Tiene una previsión de puntos muy alta "
                "para el próximo partido."
            )

        elif next_fixture_points >= 5:
            reasons.append(
                "Tiene una previsión de puntos favorable "
                "para el próximo partido."
            )

        elif next_fixture_points <= 2:
            reasons.append(
                "La previsión de puntos para el próximo "
                "partido es limitada."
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
                "Tiene una valoración general excelente."
            )

        elif player_score >= 70:
            reasons.append(
                "Tiene una valoración general alta."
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

            level_labels = {
                "very_favorable": "muy favorable",
                "favorable": "favorable",
                "balanced": "equilibrado",
                "difficult": "exigente",
                "very_difficult": (
                    "muy complicado"
                ),
                "unknown": "desconocido",
            }

            context_label = (
                level_labels.get(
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
                "El contexto del próximo rival mejora "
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

        if not reasons:
            reasons.append(
                "Es una de las opciones más equilibradas "
                "dentro del once titular."
            )

        return reasons