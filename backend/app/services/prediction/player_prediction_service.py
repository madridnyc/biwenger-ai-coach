from __future__ import annotations

from statistics import mean, pstdev

from sqlalchemy.orm import Session

from app.models.player import Player
from app.models.player_snapshot import PlayerSnapshot
from app.schemas.player_prediction import (
    PlayerPredictionResponse,
)
from app.services.fixtures import (
    PlayerFixtureContextService,
)
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)


class PlayerPredictionService:
    MAX_SNAPSHOTS = 5
    PREVIOUS_SEASON_MATCHES_REFERENCE = 38

    POSITION_BASELINES = {
        "goalkeeper": 4.0,
        "defender": 3.8,
        "midfielder": 4.2,
        "forward": 4.3,
        "unknown": 3.5,
    }

    POSITION_EXPECTED_MINUTES = {
        "goalkeeper": 90,
        "defender": 82,
        "midfielder": 78,
        "forward": 75,
        "unknown": 70,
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
        self.score_service = PlayerScoreService()
        self.fixture_context_service = (
            PlayerFixtureContextService()
        )

    def predict_player(
        self,
        db: Session,
        player_id: int,
    ) -> PlayerPredictionResponse | None:
        player = db.get(
            Player,
            player_id,
        )

        if player is None:
            return None

        snapshots = (
            db.query(PlayerSnapshot)
            .filter(
                PlayerSnapshot.player_id
                == player_id
            )
            .order_by(
                PlayerSnapshot.captured_at.desc(),
                PlayerSnapshot.id.desc(),
            )
            .limit(self.MAX_SNAPSHOTS)
            .all()
        )

        snapshots.reverse()

        player_score = (
            self.score_service.get_player_score(
                db=db,
                player_id=player_id,
            )
        )

        fixture_context = (
            self.fixture_context_service
            .get_player_context(
                db=db,
                player_id=player_id,
            )
        )

        current_snapshot = (
            snapshots[-1]
            if snapshots
            else None
        )

        current_price = (
            current_snapshot.price
            if current_snapshot is not None
            else player.price
        )

        current_points = (
            current_snapshot.points
            if current_snapshot is not None
            else player.points
        )

        current_average_points = (
            current_snapshot.average_points
            if current_snapshot is not None
            else player.average_points
        )

        current_matches_played = (
            current_snapshot.matches_played
            if current_snapshot is not None
            else player.matches_played
        )

        previous_season_points = (
            current_snapshot.previous_season_points
            if current_snapshot is not None
            else player.previous_season_points
        )

        current_price_increment = (
            current_snapshot.price_increment
            if current_snapshot is not None
            else player.price_increment
        )

        injured = (
            current_snapshot.injured
            if current_snapshot is not None
            else player.injured
        )

        current_status = (
            current_snapshot.status
            if current_snapshot is not None
            else player.status
        )

        price_changes = self._calculate_changes(
            [
                snapshot.price
                for snapshot in snapshots
            ]
        )

        points_changes = self._calculate_changes(
            [
                snapshot.points
                for snapshot in snapshots
            ]
        )

        average_price_change = self._average(
            price_changes
        )

        average_points_change = self._average(
            points_changes
        )

        predicted_price = max(
            0,
            round(
                current_price
                + average_price_change
            ),
        )

        predicted_accumulated_points = max(
            0,
            round(
                current_points
                + average_points_change
            ),
        )

        price_direction = (
            self._calculate_direction(
                average_price_change
            )
            if snapshots
            else "unknown"
        )

        score_value = (
            player_score.score
            if player_score is not None
            else 50
        )

        data_phase = self._detect_data_phase(
            matches_played=current_matches_played,
            average_points=current_average_points,
            points=current_points,
        )

        previous_season_average = (
            self._calculate_previous_season_average(
                previous_season_points
            )
        )

        historical_reference = (
            self._calculate_historical_reference(
                player=player,
                snapshots=snapshots,
                data_phase=data_phase,
                previous_season_average=(
                    previous_season_average
                ),
            )
        )

        position_baseline = (
            self.POSITION_BASELINES.get(
                player.position,
                self.POSITION_BASELINES[
                    "unknown"
                ],
            )
        )

        fixture_adjustment = (
            self._calculate_fixture_adjustment(
                fixture_context_score=(
                    fixture_context.context_score
                    if fixture_context is not None
                    else None
                ),
                fixture_confidence=(
                    fixture_context.confidence
                    if fixture_context is not None
                    else 0.0
                ),
                is_home=(
                    fixture_context.is_home
                    if fixture_context is not None
                    else None
                ),
            )
        )

        market_adjustment = (
            self._calculate_market_adjustment(
                price=current_price,
                price_increment=(
                    current_price_increment
                ),
            )
        )

        starting_probability = (
            self._calculate_starting_probability(
                score=score_value,
                injured=injured,
                status=current_status,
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
                injured=injured,
                status=current_status,
            )
        )

        next_fixture_points = (
            self._calculate_next_fixture_points(
                data_phase=data_phase,
                score=score_value,
                current_average_points=(
                    current_average_points
                ),
                previous_season_average=(
                    previous_season_average
                ),
                historical_reference=(
                    historical_reference
                ),
                position_baseline=(
                    position_baseline
                ),
                fixture_adjustment=(
                    fixture_adjustment
                ),
                market_adjustment=(
                    market_adjustment
                ),
                expected_minutes=(
                    expected_minutes
                ),
                starting_probability=(
                    starting_probability
                ),
                injured=injured,
                status=current_status,
            )
        )

        confidence = self._calculate_confidence(
            snapshots=snapshots,
            price_changes=price_changes,
            points_changes=points_changes,
            player_score_confidence=(
                player_score.confidence
                if player_score is not None
                else 0.0
            ),
            fixture_confidence=(
                fixture_context.confidence
                if fixture_context is not None
                else 0.0
            ),
            fixture_available=(
                fixture_context is not None
            ),
            starting_probability=(
                starting_probability
            ),
            expected_minutes=(
                expected_minutes
            ),
            injured=injured,
            status=current_status,
            data_phase=data_phase,
            previous_season_points=(
                previous_season_points
            ),
        )

        reasons = self._build_reasons(
            player=player,
            data_phase=data_phase,
            score=score_value,
            historical_reference=(
                historical_reference
            ),
            previous_season_average=(
                previous_season_average
            ),
            position_baseline=(
                position_baseline
            ),
            fixture_context_score=(
                fixture_context.context_score
                if fixture_context is not None
                else None
            ),
            fixture_context_level=(
                fixture_context.context_level
                if fixture_context is not None
                else None
            ),
            opponent_name=(
                fixture_context.opponent_name
                if fixture_context is not None
                else None
            ),
            is_home=(
                fixture_context.is_home
                if fixture_context is not None
                else None
            ),
            fixture_adjustment=(
                fixture_adjustment
            ),
            market_adjustment=(
                market_adjustment
            ),
            price_increment=(
                current_price_increment
            ),
            expected_minutes=(
                expected_minutes
            ),
            starting_probability=(
                starting_probability
            ),
        )

        warnings = self._build_warnings(
            snapshots=snapshots,
            fixture_available=(
                fixture_context is not None
            ),
            injured=injured,
            status=current_status,
            historical_reference=(
                historical_reference
            ),
            data_phase=data_phase,
            previous_season_points=(
                previous_season_points
            ),
        )

        return PlayerPredictionResponse(
            player_id=player.id,
            player_name=player.name,
            snapshots_count=len(
                player.snapshots
            ),
            snapshots_used=len(
                snapshots
            ),
            current_price=current_price,
            predicted_price=predicted_price,
            average_price_change=round(
                average_price_change,
                2,
            ),
            price_direction=price_direction,
            current_points=current_points,
            predicted_points=(
                predicted_accumulated_points
            ),
            average_points_change=round(
                average_points_change,
                2,
            ),
            next_fixture_points=(
                next_fixture_points
            ),
            confidence=confidence,
            injured=injured,
            player_score=score_value,
            player_grade=(
                player_score.grade
                if player_score is not None
                else None
            ),
            historical_points_reference=round(
                historical_reference,
                2,
            ),
            position_baseline=round(
                position_baseline,
                2,
            ),
            fixture_context_score=(
                fixture_context.context_score
                if fixture_context is not None
                else None
            ),
            fixture_context_level=(
                fixture_context.context_level
                if fixture_context is not None
                else None
            ),
            fixture_adjustment=round(
                fixture_adjustment,
                2,
            ),
            opponent_name=(
                fixture_context.opponent_name
                if fixture_context is not None
                else None
            ),
            is_home=(
                fixture_context.is_home
                if fixture_context is not None
                else None
            ),
            expected_minutes=(
                expected_minutes
            ),
            starting_probability=(
                starting_probability
            ),
            reasons=reasons,
            warnings=warnings,
        )

    @staticmethod
    def _detect_data_phase(
        *,
        matches_played: int,
        average_points: float,
        points: int,
    ) -> str:
        if (
            matches_played <= 0
            and average_points <= 0
            and points <= 0
        ):
            return "preseason"

        if matches_played <= 3:
            return "early_season"

        if matches_played <= 8:
            return "transition"

        return "current_season"

    @classmethod
    def _calculate_previous_season_average(
        cls,
        previous_season_points: int,
    ) -> float:
        if previous_season_points <= 0:
            return 0.0

        return round(
            max(
                0.0,
                min(
                    10.0,
                    (
                        previous_season_points
                        / cls.PREVIOUS_SEASON_MATCHES_REFERENCE
                    ),
                ),
            ),
            2,
        )

    @classmethod
    def _calculate_historical_reference(
        cls,
        *,
        player: Player,
        snapshots: list[PlayerSnapshot],
        data_phase: str,
        previous_season_average: float,
    ) -> float:
        recent_averages = [
            snapshot.average_points
            for snapshot in snapshots
            if snapshot.average_points > 0
        ]

        recent_reference = (
            mean(recent_averages)
            if recent_averages
            else 0.0
        )

        current_average = max(
            0.0,
            player.average_points,
        )

        position_baseline = (
            cls.POSITION_BASELINES.get(
                player.position,
                cls.POSITION_BASELINES[
                    "unknown"
                ],
            )
        )

        if data_phase == "preseason":
            if previous_season_average > 0:
                reference = (
                    previous_season_average * 0.75
                    + position_baseline * 0.25
                )
            else:
                reference = position_baseline

        elif data_phase == "early_season":
            reference = (
                current_average * 0.35
                + recent_reference * 0.20
                + previous_season_average * 0.30
                + position_baseline * 0.15
            )

        elif data_phase == "transition":
            reference = (
                current_average * 0.50
                + recent_reference * 0.25
                + previous_season_average * 0.15
                + position_baseline * 0.10
            )

        else:
            reference = (
                current_average * 0.60
                + recent_reference * 0.30
                + position_baseline * 0.10
            )

        return max(
            0.0,
            min(
                15.0,
                reference,
            ),
        )

    @staticmethod
    def _calculate_fixture_adjustment(
        *,
        fixture_context_score: int | None,
        fixture_confidence: float,
        is_home: bool | None,
    ) -> float:
        if fixture_context_score is None:
            return 0.0

        normalized_score = max(
            0,
            min(
                100,
                fixture_context_score,
            ),
        )

        normalized_confidence = max(
            0.0,
            min(
                1.0,
                fixture_confidence,
            ),
        )

        context_adjustment = (
            (normalized_score - 50)
            / 25
            * normalized_confidence
        )

        location_adjustment = 0.0

        if is_home is True:
            location_adjustment = 0.20

        elif is_home is False:
            location_adjustment = -0.10

        adjustment = (
            context_adjustment
            + location_adjustment
        )

        return max(
            -2.0,
            min(
                2.0,
                adjustment,
            ),
        )

    @staticmethod
    def _calculate_market_adjustment(
        *,
        price: int,
        price_increment: int,
    ) -> float:
        if price <= 0 or price_increment == 0:
            return 0.0

        increment_ratio = (
            price_increment / price
        )

        adjustment = increment_ratio * 8

        return round(
            max(
                -0.50,
                min(
                    0.50,
                    adjustment,
                ),
            ),
            2,
        )

    @staticmethod
    def _calculate_starting_probability(
        *,
        score: int,
        injured: bool,
        status: str,
        previous_season_average: float,
    ) -> float:
        normalized_status = (
            status.strip().lower()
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

        if normalized_status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            probability *= 0.65

        elif normalized_status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
        }:
            probability *= 0.20

        elif normalized_status in {
            "suspended",
            "sanctioned",
            "sancionado",
        }:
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
        )

        if normalized_status in {
            "suspended",
            "sanctioned",
            "sancionado",
            "out",
            "unavailable",
        }:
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
                expected_minutes * 0.40
            )

        return max(
            0,
            min(
                90,
                expected_minutes,
            ),
        )

    @staticmethod
    def _calculate_next_fixture_points(
        *,
        data_phase: str,
        score: int,
        current_average_points: float,
        previous_season_average: float,
        historical_reference: float,
        position_baseline: float,
        fixture_adjustment: float,
        market_adjustment: float,
        expected_minutes: int,
        starting_probability: float,
        injured: bool,
        status: str,
    ) -> int:
        normalized_score = max(
            0,
            min(
                100,
                score,
            ),
        )

        score_points = (
            normalized_score / 12
        )

        if data_phase == "preseason":
            raw_points = (
                score_points * 0.30
                + previous_season_average * 0.25
                + position_baseline * 0.10
                + (
                    starting_probability * 8
                ) * 0.20
                + fixture_adjustment
                + market_adjustment
            )

            if previous_season_average <= 0:
                raw_points *= 0.88

        elif data_phase == "early_season":
            raw_points = (
                score_points * 0.30
                + current_average_points * 0.20
                + previous_season_average * 0.15
                + historical_reference * 0.15
                + position_baseline * 0.05
                + fixture_adjustment
                + market_adjustment
            )

        elif data_phase == "transition":
            raw_points = (
                score_points * 0.30
                + current_average_points * 0.30
                + historical_reference * 0.20
                + previous_season_average * 0.05
                + fixture_adjustment
                + market_adjustment
            )

        else:
            raw_points = (
                score_points * 0.30
                + current_average_points * 0.40
                + historical_reference * 0.20
                + fixture_adjustment
                + market_adjustment
            )

        minutes_factor = max(
            0.0,
            min(
                1.0,
                expected_minutes / 75,
            ),
        )

        raw_points *= (
            0.45
            + minutes_factor * 0.55
        )

        normalized_status = (
            status.strip().lower()
        )

        if injured:
            raw_points *= 0.45

        if normalized_status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            raw_points *= 0.75

        elif normalized_status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
        }:
            raw_points *= 0.30

        elif normalized_status in {
            "suspended",
            "sanctioned",
            "sancionado",
        }:
            return 0

        return round(
            max(
                0.0,
                min(
                    15.0,
                    raw_points,
                ),
            )
        )

    @staticmethod
    def _calculate_changes(
        values: list[int],
    ) -> list[int]:
        return [
            current - previous
            for previous, current in zip(
                values,
                values[1:],
            )
        ]

    @staticmethod
    def _average(
        values: list[int],
    ) -> float:
        if not values:
            return 0.0

        return mean(values)

    @staticmethod
    def _calculate_direction(
        average_change: float,
    ) -> str:
        if average_change > 0:
            return "rising"

        if average_change < 0:
            return "falling"

        return "stable"

    @classmethod
    def _calculate_confidence(
        cls,
        *,
        snapshots: list[PlayerSnapshot],
        price_changes: list[int],
        points_changes: list[int],
        player_score_confidence: float,
        fixture_confidence: float,
        fixture_available: bool,
        starting_probability: float,
        expected_minutes: int,
        injured: bool,
        status: str,
        data_phase: str,
        previous_season_points: int,
    ) -> float:
        if not snapshots:
            return 0.0

        history_factor = min(
            len(snapshots) / cls.MAX_SNAPSHOTS,
            1.0,
        )

        price_consistency = (
            cls._calculate_consistency(
                price_changes
            )
        )

        points_consistency = (
            cls._calculate_consistency(
                points_changes
            )
        )

        normalized_score_confidence = max(
            0.0,
            min(
                1.0,
                player_score_confidence,
            ),
        )

        normalized_fixture_confidence = max(
            0.0,
            min(
                1.0,
                fixture_confidence,
            ),
        )

        normalized_starting_probability = max(
            0.0,
            min(
                1.0,
                starting_probability,
            ),
        )

        minutes_factor = max(
            0.0,
            min(
                1.0,
                expected_minutes / 90,
            ),
        )

        confidence = (
            history_factor * 0.15
            + price_consistency * 0.08
            + points_consistency * 0.10
            + normalized_score_confidence * 0.22
            + normalized_fixture_confidence * 0.12
            + normalized_starting_probability * 0.20
            + minutes_factor * 0.13
        )

        if data_phase == "preseason":
            confidence *= 0.90

            if previous_season_points <= 0:
                confidence *= 0.88

        elif data_phase == "early_season":
            confidence *= 0.93

        if not fixture_available:
            confidence *= 0.90

        normalized_status = (
            status.strip().lower()
        )

        if injured:
            confidence *= 0.60

        if normalized_status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            confidence *= 0.78

        elif normalized_status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
        }:
            confidence *= 0.45

        elif normalized_status in {
            "suspended",
            "sanctioned",
            "sancionado",
        }:
            confidence *= 0.20

        return round(
            max(
                0.0,
                min(
                    0.95,
                    confidence,
                ),
            ),
            2,
        )

    @staticmethod
    def _calculate_consistency(
        changes: list[int],
    ) -> float:
        if not changes:
            return 0.50

        if len(changes) == 1:
            return 0.65

        average_absolute_change = mean(
            abs(change)
            for change in changes
        )

        if average_absolute_change == 0:
            return 1.0

        volatility = pstdev(
            changes
        )

        volatility_ratio = min(
            volatility
            / average_absolute_change,
            1.0,
        )

        return round(
            max(
                0.0,
                min(
                    1.0,
                    1.0 - volatility_ratio,
                ),
            ),
            4,
        )

    @classmethod
    def _build_reasons(
        cls,
        *,
        player: Player,
        data_phase: str,
        score: int,
        historical_reference: float,
        previous_season_average: float,
        position_baseline: float,
        fixture_context_score: int | None,
        fixture_context_level: str | None,
        opponent_name: str | None,
        is_home: bool | None,
        fixture_adjustment: float,
        market_adjustment: float,
        price_increment: int,
        expected_minutes: int,
        starting_probability: float,
    ) -> list[str]:
        reasons: list[str] = []

        if data_phase == "preseason":
            reasons.append(
                "La predicción está calculada en modo "
                "pretemporada."
            )

        reasons.append(
            "La valoración general del jugador es "
            f"{score}/100."
        )

        if previous_season_average > 0:
            reasons.append(
                "La media estimada de la temporada anterior "
                f"es {previous_season_average:.2f} puntos."
            )

        reasons.append(
            "La referencia histórica utilizada es "
            f"{historical_reference:.2f} puntos."
        )

        reasons.append(
            "La referencia para su posición es "
            f"{position_baseline:.2f} puntos."
        )

        reasons.append(
            f"Se estiman {expected_minutes} minutos "
            "de participación."
        )

        reasons.append(
            "La probabilidad estimada de titularidad "
            f"es del {round(starting_probability * 100)} %."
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
                f"El próximo partido es {location} "
                f"contra {opponent_name}, con un contexto "
                f"{context_label} "
                f"de {fixture_context_score}/100."
            )

            if fixture_adjustment > 0:
                reasons.append(
                    "El próximo partido mejora la predicción "
                    f"en {fixture_adjustment:.2f} punto(s)."
                )

            elif fixture_adjustment < 0:
                reasons.append(
                    "El próximo partido reduce la predicción "
                    f"en {abs(fixture_adjustment):.2f} punto(s)."
                )

        if price_increment > 0:
            reasons.append(
                "El jugador presenta una tendencia actual "
                "de mercado positiva."
            )

        elif price_increment < 0:
            reasons.append(
                "El jugador presenta una tendencia actual "
                "de mercado negativa."
            )

        if market_adjustment != 0:
            reasons.append(
                "La tendencia de mercado modifica la "
                f"previsión en {market_adjustment:+.2f} puntos."
            )

        if player.injured:
            reasons.append(
                "La lesión reduce notablemente la previsión."
            )

        return reasons

    @staticmethod
    def _build_warnings(
        *,
        snapshots: list[PlayerSnapshot],
        fixture_available: bool,
        injured: bool,
        status: str,
        historical_reference: float,
        data_phase: str,
        previous_season_points: int,
    ) -> list[str]:
        warnings: list[str] = []

        if data_phase == "preseason":
            warnings.append(
                "La temporada actual todavía no dispone "
                "de partidos ni puntos reales."
            )

            warnings.append(
                "Los snapshots disponibles son registros "
                "de pretemporada y no equivalen a jornadas."
            )

        if (
            data_phase == "preseason"
            and previous_season_points <= 0
        ):
            warnings.append(
                "El jugador no dispone de una referencia "
                "de puntos de la temporada anterior."
            )

        if len(snapshots) < 3:
            warnings.append(
                "El histórico disponible todavía "
                "es limitado."
            )

        if not fixture_available:
            warnings.append(
                "No existe un próximo partido disponible "
                "para ajustar la predicción."
            )

        if historical_reference <= 0:
            warnings.append(
                "No existe una referencia histórica fiable "
                "de puntos."
            )

        if injured:
            warnings.append(
                "El jugador figura como lesionado."
            )

        normalized_status = (
            status.strip().lower()
        )

        if normalized_status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            warnings.append(
                "La disponibilidad del jugador es dudosa."
            )

        if normalized_status in {
            "suspended",
            "sanctioned",
            "sancionado",
        }:
            warnings.append(
                "El jugador figura como sancionado."
            )

        return warnings
