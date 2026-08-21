from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.player import Player
from app.schemas.player_role import PlayerRoleResponse
from app.services.prediction import PlayerPredictionService
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)


class PlayerRoleService:
    ROLE_LABELS = {
        "goalkeeper": (
            "goalkeeper",
            None,
        ),
        "defender": (
            "defensive_defender",
            "ball_playing_defender",
        ),
        "midfielder": (
            "central_midfielder",
            "creative_midfielder",
        ),
        "forward": (
            "striker",
            "second_striker",
        ),
        "unknown": (
            "unknown",
            None,
        ),
    }

    ROLE_NAMES = {
        "goalkeeper": "Portero",
        "defensive_defender": "Defensa defensivo",
        "ball_playing_defender": (
            "Defensa con salida de balón"
        ),
        "defensive_midfielder": (
            "Centrocampista defensivo"
        ),
        "central_midfielder": (
            "Centrocampista central"
        ),
        "creative_midfielder": (
            "Centrocampista creativo"
        ),
        "second_striker": "Segundo delantero",
        "striker": "Delantero centro",
        "unknown": "Rol desconocido",
    }

    def __init__(self) -> None:
        self.prediction_service = (
            PlayerPredictionService()
        )

        self.score_service = (
            PlayerScoreService()
        )

    def get_player_role(
        self,
        db: Session,
        *,
        player_id: int,
    ) -> PlayerRoleResponse | None:
        player = db.get(
            Player,
            player_id,
        )

        if player is None:
            return None

        prediction = (
            self.prediction_service.predict_player(
                db=db,
                player_id=player_id,
            )
        )

        player_score = (
            self.score_service.get_player_score(
                db=db,
                player_id=player_id,
            )
        )

        if prediction is None:
            return None

        score_value = (
            player_score.score
            if player_score is not None
            else prediction.player_score
        )

        primary_role, secondary_role = (
            self._infer_roles(
                player=player,
                score=score_value,
                historical_reference=(
                    prediction
                    .historical_points_reference
                ),
                starting_probability=(
                    prediction
                    .starting_probability
                ),
            )
        )

        primary_role_name = self.ROLE_NAMES.get(
            primary_role,
            primary_role,
        )

        secondary_role_name = (
            self.ROLE_NAMES.get(
                secondary_role,
                secondary_role,
            )
            if secondary_role is not None
            else None
        )

        attack_rating = (
            self._calculate_attack_rating(
                position=player.position,
                score=score_value,
                historical_reference=(
                    prediction
                    .historical_points_reference
                ),
                next_fixture_points=(
                    prediction.next_fixture_points
                ),
            )
        )

        defense_rating = (
            self._calculate_defense_rating(
                position=player.position,
                score=score_value,
                fixture_context_score=(
                    prediction
                    .fixture_context_score
                ),
            )
        )

        creation_rating = (
            self._calculate_creation_rating(
                position=player.position,
                score=score_value,
                historical_reference=(
                    prediction
                    .historical_points_reference
                ),
            )
        )

        reliability_rating = (
            self._calculate_reliability_rating(
                score=score_value,
                starting_probability=(
                    prediction
                    .starting_probability
                ),
                expected_minutes=(
                    prediction.expected_minutes
                ),
                prediction_confidence=(
                    prediction.confidence
                ),
                injured=prediction.injured,
            )
        )

        goal_probability = (
            self._calculate_goal_probability(
                position=player.position,
                attack_rating=attack_rating,
                expected_minutes=(
                    prediction.expected_minutes
                ),
                fixture_context_score=(
                    prediction
                    .fixture_context_score
                ),
            )
        )

        assist_probability = (
            self._calculate_assist_probability(
                position=player.position,
                creation_rating=creation_rating,
                expected_minutes=(
                    prediction.expected_minutes
                ),
            )
        )

        clean_sheet_probability = (
            self._calculate_clean_sheet_probability(
                position=player.position,
                fixture_context_score=(
                    prediction
                    .fixture_context_score
                ),
                is_home=prediction.is_home,
            )
        )

        card_risk = (
            self._calculate_card_risk(
                position=player.position,
                injured=prediction.injured,
            )
        )

        rotation_risk = (
            self._calculate_rotation_risk(
                starting_probability=(
                    prediction
                    .starting_probability
                ),
                expected_minutes=(
                    prediction.expected_minutes
                ),
                injured=prediction.injured,
                status=player.status,
            )
        )

        reasons = self._build_reasons(
            player=player,
            primary_role_name=primary_role_name,
            attack_rating=attack_rating,
            defense_rating=defense_rating,
            creation_rating=creation_rating,
            reliability_rating=(
                reliability_rating
            ),
            goal_probability=(
                goal_probability
            ),
            assist_probability=(
                assist_probability
            ),
            clean_sheet_probability=(
                clean_sheet_probability
            ),
        )

        warnings = self._build_warnings(
            player=player,
            prediction_confidence=(
                prediction.confidence
            ),
            historical_reference=(
                prediction
                .historical_points_reference
            ),
        )

        return PlayerRoleResponse(
            player_id=player.id,
            player_name=player.name,
            position=player.position,
            primary_role=primary_role,
            primary_role_name=primary_role_name,
            secondary_role=secondary_role,
            secondary_role_name=(
                secondary_role_name
            ),
            attack_rating=attack_rating,
            defense_rating=defense_rating,
            creation_rating=creation_rating,
            reliability_rating=(
                reliability_rating
            ),
            goal_probability=(
                goal_probability
            ),
            assist_probability=(
                assist_probability
            ),
            clean_sheet_probability=(
                clean_sheet_probability
            ),
            card_risk=card_risk,
            rotation_risk=rotation_risk,
            expected_minutes=(
                prediction.expected_minutes
            ),
            starting_probability=(
                prediction.starting_probability
            ),
            confidence=prediction.confidence,
            reasons=reasons,
            warnings=warnings,
        )

    @classmethod
    def _infer_roles(
        cls,
        *,
        player: Player,
        score: int,
        historical_reference: float,
        starting_probability: float,
    ) -> tuple[str, str | None]:
        position = player.position

        if position == "goalkeeper":
            return (
                "goalkeeper",
                None,
            )

        if position == "defender":
            if (
                score >= 65
                and historical_reference >= 3.5
            ):
                return (
                    "ball_playing_defender",
                    "defensive_defender",
                )

            return (
                "defensive_defender",
                "ball_playing_defender",
            )

        if position == "midfielder":
            if (
                score >= 65
                and historical_reference >= 3.5
            ):
                return (
                    "creative_midfielder",
                    "central_midfielder",
                )

            if starting_probability >= 0.80:
                return (
                    "central_midfielder",
                    "defensive_midfielder",
                )

            return (
                "defensive_midfielder",
                "central_midfielder",
            )

        if position == "forward":
            if (
                score >= 65
                or historical_reference >= 3.5
            ):
                return (
                    "striker",
                    "second_striker",
                )

            return (
                "second_striker",
                "striker",
            )

        return cls.ROLE_LABELS["unknown"]

    @staticmethod
    def _calculate_attack_rating(
        *,
        position: str,
        score: int,
        historical_reference: float,
        next_fixture_points: int,
    ) -> int:
        position_base = {
            "goalkeeper": 5,
            "defender": 25,
            "midfielder": 60,
            "forward": 80,
            "unknown": 35,
        }.get(
            position,
            35,
        )

        historical_factor = min(
            historical_reference / 10 * 100,
            100,
        )

        fixture_points_factor = min(
            next_fixture_points / 8 * 100,
            100,
        )

        rating = (
            position_base * 0.45
            + score * 0.25
            + historical_factor * 0.15
            + fixture_points_factor * 0.15
        )

        return round(
            max(
                0,
                min(
                    100,
                    rating,
                ),
            )
        )

    @staticmethod
    def _calculate_defense_rating(
        *,
        position: str,
        score: int,
        fixture_context_score: int | None,
    ) -> int:
        position_base = {
            "goalkeeper": 90,
            "defender": 75,
            "midfielder": 45,
            "forward": 20,
            "unknown": 40,
        }.get(
            position,
            40,
        )

        context = (
            fixture_context_score
            if fixture_context_score is not None
            else 50
        )

        rating = (
            position_base * 0.55
            + score * 0.25
            + context * 0.20
        )

        return round(
            max(
                0,
                min(
                    100,
                    rating,
                ),
            )
        )

    @staticmethod
    def _calculate_creation_rating(
        *,
        position: str,
        score: int,
        historical_reference: float,
    ) -> int:
        position_base = {
            "goalkeeper": 10,
            "defender": 35,
            "midfielder": 75,
            "forward": 55,
            "unknown": 40,
        }.get(
            position,
            40,
        )

        historical_factor = min(
            historical_reference / 10 * 100,
            100,
        )

        rating = (
            position_base * 0.55
            + score * 0.25
            + historical_factor * 0.20
        )

        return round(
            max(
                0,
                min(
                    100,
                    rating,
                ),
            )
        )

    @staticmethod
    def _calculate_reliability_rating(
        *,
        score: int,
        starting_probability: float,
        expected_minutes: int,
        prediction_confidence: float,
        injured: bool,
    ) -> int:
        normalized_starting_probability = max(
            0.0,
            min(
                1.0,
                starting_probability,
            ),
        )

        normalized_minutes = max(
            0.0,
            min(
                1.0,
                expected_minutes / 90,
            ),
        )

        normalized_confidence = max(
            0.0,
            min(
                1.0,
                prediction_confidence,
            ),
        )

        rating = (
            score * 0.30
            + normalized_starting_probability
            * 100
            * 0.30
            + normalized_minutes
            * 100
            * 0.20
            + normalized_confidence
            * 100
            * 0.20
        )

        if injured:
            rating *= 0.45

        return round(
            max(
                0,
                min(
                    100,
                    rating,
                ),
            )
        )

    @staticmethod
    def _calculate_goal_probability(
        *,
        position: str,
        attack_rating: int,
        expected_minutes: int,
        fixture_context_score: int | None,
    ) -> float:
        position_base = {
            "goalkeeper": 0.001,
            "defender": 0.025,
            "midfielder": 0.060,
            "forward": 0.140,
            "unknown": 0.040,
        }.get(
            position,
            0.040,
        )

        normalized_attack = max(
            0.0,
            min(
                1.0,
                attack_rating / 100,
            ),
        )

        minutes_factor = max(
            0.0,
            min(
                1.0,
                expected_minutes / 90,
            ),
        )

        context_score = (
            fixture_context_score
            if fixture_context_score is not None
            else 50
        )

        context_adjustment = (
            (context_score - 50)
            / 50
            * 0.025
        )

        probability = (
            position_base
            + normalized_attack * 0.060
            + minutes_factor * 0.040
            + context_adjustment
        )

        maximum_probability = {
            "goalkeeper": 0.02,
            "defender": 0.15,
            "midfielder": 0.28,
            "forward": 0.48,
            "unknown": 0.20,
        }.get(
            position,
            0.20,
        )

        return round(
            max(
                0.0,
                min(
                    maximum_probability,
                    probability,
                ),
            ),
            2,
        )

    @staticmethod
    def _calculate_assist_probability(
        *,
        position: str,
        creation_rating: int,
        expected_minutes: int,
    ) -> float:
        position_base = {
            "goalkeeper": 0.005,
            "defender": 0.040,
            "midfielder": 0.090,
            "forward": 0.065,
            "unknown": 0.040,
        }.get(
            position,
            0.040,
        )

        normalized_creation = max(
            0.0,
            min(
                1.0,
                creation_rating / 100,
            ),
        )

        minutes_factor = max(
            0.0,
            min(
                1.0,
                expected_minutes / 90,
            ),
        )

        probability = (
            position_base
            + normalized_creation * 0.120
            + minutes_factor * 0.050
        )

        maximum_probability = {
            "goalkeeper": 0.05,
            "defender": 0.22,
            "midfielder": 0.35,
            "forward": 0.28,
            "unknown": 0.22,
        }.get(
            position,
            0.22,
        )

        return round(
            max(
                0.0,
                min(
                    maximum_probability,
                    probability,
                ),
            ),
            2,
        )

    @staticmethod
    def _calculate_clean_sheet_probability(
        *,
        position: str,
        fixture_context_score: int | None,
        is_home: bool | None,
    ) -> float:
        if position not in {
            "goalkeeper",
            "defender",
        }:
            return 0.0

        context = (
            fixture_context_score
            if fixture_context_score is not None
            else 50
        )

        probability = (
            0.18
            + context / 100 * 0.32
        )

        if is_home is True:
            probability += 0.05

        elif is_home is False:
            probability -= 0.03

        return round(
            max(
                0.05,
                min(
                    0.70,
                    probability,
                ),
            ),
            2,
        )

    @staticmethod
    def _calculate_card_risk(
        *,
        position: str,
        injured: bool,
    ) -> float:
        risk = {
            "goalkeeper": 0.08,
            "defender": 0.25,
            "midfielder": 0.22,
            "forward": 0.15,
            "unknown": 0.18,
        }.get(
            position,
            0.18,
        )

        if injured:
            risk *= 0.80

        return round(
            max(
                0.0,
                min(
                    0.60,
                    risk,
                ),
            ),
            2,
        )

    @staticmethod
    def _calculate_rotation_risk(
        *,
        starting_probability: float,
        expected_minutes: int,
        injured: bool,
        status: str,
    ) -> float:
        normalized_starting_probability = max(
            0.0,
            min(
                1.0,
                starting_probability,
            ),
        )

        risk = (
            1.0
            - normalized_starting_probability
        )

        if expected_minutes < 60:
            risk += 0.10

        normalized_status = (
            status.strip().lower()
        )

        if injured:
            risk += 0.30

        if normalized_status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            risk += 0.20

        elif normalized_status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
        }:
            risk += 0.35

        elif normalized_status in {
            "suspended",
            "sanctioned",
            "sancionado",
        }:
            return 1.0

        return round(
            max(
                0.0,
                min(
                    1.0,
                    risk,
                ),
            ),
            2,
        )

    @staticmethod
    def _build_reasons(
        *,
        player: Player,
        primary_role_name: str,
        attack_rating: int,
        defense_rating: int,
        creation_rating: int,
        reliability_rating: int,
        goal_probability: float,
        assist_probability: float,
        clean_sheet_probability: float,
    ) -> list[str]:
        reasons: list[str] = [
            (
                "El perfil principal estimado es "
                f"{primary_role_name}."
            ),
            (
                "Valoración ofensiva estimada: "
                f"{attack_rating}/100."
            ),
            (
                "Valoración defensiva estimada: "
                f"{defense_rating}/100."
            ),
            (
                "Capacidad de creación estimada: "
                f"{creation_rating}/100."
            ),
            (
                "Fiabilidad estimada: "
                f"{reliability_rating}/100."
            ),
            (
                "Probabilidad estimada de gol: "
                f"{round(goal_probability * 100)} %."
            ),
            (
                "Probabilidad estimada de asistencia: "
                f"{round(assist_probability * 100)} %."
            ),
        ]

        if clean_sheet_probability > 0:
            reasons.append(
                "Probabilidad estimada de portería a cero: "
                f"{round(clean_sheet_probability * 100)} %."
            )

        if attack_rating >= 70:
            reasons.append(
                "Presenta un perfil claramente ofensivo."
            )

        if defense_rating >= 70:
            reasons.append(
                "Presenta un perfil defensivo destacado."
            )

        if creation_rating >= 70:
            reasons.append(
                "Destaca por su capacidad estimada "
                "de creación."
            )

        if reliability_rating >= 75:
            reasons.append(
                "Su disponibilidad y rendimiento esperado "
                "lo convierten en un jugador fiable."
            )

        if player.injured:
            reasons.append(
                "El estado físico reduce la fiabilidad "
                "actual del perfil."
            )

        return reasons

    @staticmethod
    def _build_warnings(
        *,
        player: Player,
        prediction_confidence: float,
        historical_reference: float,
    ) -> list[str]:
        warnings: list[str] = []

        if prediction_confidence < 0.60:
            warnings.append(
                "La confianza del perfil todavía "
                "es limitada."
            )

        if historical_reference <= 0:
            warnings.append(
                "No existe suficiente histórico para "
                "determinar el perfil con precisión."
            )

        if player.matches_played <= 0:
            warnings.append(
                "El perfil se ha estimado con datos "
                "de pretemporada."
            )

        if player.previous_season_points <= 0:
            warnings.append(
                "No existe una referencia real de puntos "
                "de la temporada anterior."
            )

        if player.injured:
            warnings.append(
                "El jugador figura como lesionado."
            )

        normalized_status = (
            player.status.strip().lower()
        )

        if normalized_status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            warnings.append(
                "La disponibilidad del jugador es dudosa."
            )

        elif normalized_status in {
            "suspended",
            "sanctioned",
            "sancionado",
        }:
            warnings.append(
                "El jugador figura como sancionado."
            )

        return warnings