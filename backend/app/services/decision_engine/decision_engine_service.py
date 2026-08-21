from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.player import Player
from app.schemas.player_decision import (
    DecisionFactorResponse,
    PlayerDecisionResponse,
)
from app.services.analytics import PlayerAnalyticsService
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)


@dataclass(frozen=True)
class DecisionContext:
    score: int
    confidence: float

    current_price: int
    fantasy_price: int
    price_increment: int

    effective_average_points: float
    effective_points_per_million: float

    previous_season_points: int
    matches_played: int

    status: str
    status_info: str | None

    trend: str
    data_phase: str
    snapshots_count: int


class FootballDecisionEngineService:
    MAX_PRESEASON_ROI = 20.0
    MAX_EARLY_SEASON_ROI = 30.0
    MAX_TRANSITION_ROI = 45.0
    MAX_CURRENT_SEASON_ROI = 60.0

    MAX_PROJECTION_DAYS = 14

    def __init__(self) -> None:
        self.analytics_service = PlayerAnalyticsService()
        self.score_service = PlayerScoreService()

    def get_player_decision(
        self,
        db: Session,
        player_id: int,
    ) -> PlayerDecisionResponse | None:
        player = db.get(
            Player,
            player_id,
        )

        if player is None:
            return None

        analytics = (
            self.analytics_service.get_player_analytics(
                db=db,
                player_id=player_id,
            )
        )

        if analytics is None:
            return None

        player_score = (
            self.score_service.get_player_score(
                db=db,
                player_id=player_id,
            )
        )

        if player_score is None:
            return None

        context = DecisionContext(
            score=player_score.score,
            confidence=player_score.confidence,
            current_price=analytics.current_price,
            fantasy_price=player.fantasy_price,
            price_increment=analytics.price_increment,
            effective_average_points=(
                analytics.effective_average_points
            ),
            effective_points_per_million=(
                analytics.effective_points_per_million
            ),
            previous_season_points=(
                analytics.previous_season_points
            ),
            matches_played=analytics.matches_played,
            status=analytics.status,
            status_info=analytics.status_info,
            trend=analytics.trend,
            data_phase=analytics.data_phase,
            snapshots_count=analytics.snapshots_count,
        )

        risk_score = self._calculate_risk_score(
            context
        )

        potential_score = self._calculate_potential_score(
            context
        )

        opportunity_score = (
            self._calculate_opportunity_score(
                context=context,
                risk_score=risk_score,
                potential_score=potential_score,
            )
        )

        market_state = self._classify_market_state(
            context
        )

        expected_profit = self._calculate_expected_profit(
            context=context,
            market_state=market_state,
        )

        expected_roi_percentage = (
            self._calculate_expected_roi_percentage(
                current_price=context.current_price,
                expected_profit=expected_profit,
            )
        )

        expected_days = self._calculate_expected_days(
            context=context,
            expected_profit=expected_profit,
        )

        priority = self._calculate_priority(
            context=context,
            risk_score=risk_score,
            potential_score=potential_score,
            opportunity_score=opportunity_score,
        )

        decision = self._classify_decision(
            context=context,
            risk_score=risk_score,
            potential_score=potential_score,
            opportunity_score=opportunity_score,
            market_state=market_state,
        )

        reasons = self._build_reasons(
            context=context,
            decision=decision,
            risk_score=risk_score,
            potential_score=potential_score,
            opportunity_score=opportunity_score,
            market_state=market_state,
            expected_profit=expected_profit,
        )

        warnings = self._build_warnings(
            context
        )

        factors = self._build_factors(
            context=context,
            risk_score=risk_score,
            potential_score=potential_score,
            opportunity_score=opportunity_score,
            market_state=market_state,
        )

        confidence = self._calculate_decision_confidence(
            context=context,
            risk_score=risk_score,
        )

        return PlayerDecisionResponse(
            player_id=player.id,
            player_name=player.name,
            decision=decision,
            priority=priority,
            score=player_score.score,
            grade=player_score.grade,
            confidence=confidence,
            data_phase=analytics.data_phase,
            risk_score=risk_score,
            risk_level=self._classify_level(
                risk_score
            ),
            potential_score=potential_score,
            potential_level=self._classify_level(
                potential_score
            ),
            opportunity_score=opportunity_score,
            opportunity_level=self._classify_level(
                opportunity_score
            ),
            market_state=market_state,
            current_price=context.current_price,
            fantasy_price=context.fantasy_price,
            price_increment=context.price_increment,
            expected_profit=expected_profit,
            expected_roi_percentage=(
                expected_roi_percentage
            ),
            expected_days=expected_days,
            summary=self._build_summary(
                decision=decision,
                market_state=market_state,
                risk_score=risk_score,
                potential_score=potential_score,
            ),
            reasons=reasons,
            warnings=warnings,
            factors=factors,
        )

    @classmethod
    def _calculate_risk_score(
        cls,
        context: DecisionContext,
    ) -> int:
        risk = 20

        status = context.status.strip().lower()

        if status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
        }:
            risk += 55

        elif status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            risk += 30

        elif status in {
            "suspended",
            "sanctioned",
            "sancionado",
        }:
            risk += 25

        elif status not in {
            "",
            "ok",
            "fit",
            "active",
            "available",
        }:
            risk += 15

        if context.trend == "falling":
            risk += 15

        if context.price_increment < -100_000:
            risk += 20

        elif context.price_increment < -25_000:
            risk += 12

        elif context.price_increment < 0:
            risk += 5

        if context.effective_average_points < 2:
            risk += 12

        elif context.effective_average_points < 3:
            risk += 6

        if context.snapshots_count < 3:
            risk += 8

        if context.data_phase == "preseason":
            risk += 8

        return cls._normalize_score(
            risk
        )

    @classmethod
    def _calculate_potential_score(
        cls,
        context: DecisionContext,
    ) -> int:
        potential = 25

        if context.score >= 85:
            potential += 30

        elif context.score >= 70:
            potential += 23

        elif context.score >= 60:
            potential += 16

        elif context.score >= 50:
            potential += 9

        if context.trend == "rising":
            potential += 12

        elif context.trend == "falling":
            potential -= 12

        if context.price_increment > 100_000:
            potential += 12

        elif context.price_increment > 25_000:
            potential += 8

        elif context.price_increment > 0:
            potential += 4

        if context.effective_average_points >= 6:
            potential += 15

        elif context.effective_average_points >= 5:
            potential += 10

        elif context.effective_average_points >= 3:
            potential += 5

        if context.previous_season_points >= 200:
            potential += 12

        elif context.previous_season_points >= 120:
            potential += 8

        elif context.previous_season_points >= 60:
            potential += 4

        status = context.status.strip().lower()

        if status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
        }:
            potential -= 20

        elif status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            potential -= 10

        if context.data_phase == "preseason":
            potential = round(
                potential * 0.90
            )

        return cls._normalize_score(
            potential
        )

    @classmethod
    def _calculate_opportunity_score(
        cls,
        *,
        context: DecisionContext,
        risk_score: int,
        potential_score: int,
    ) -> int:
        opportunity = (
            context.score * 0.35
            + potential_score * 0.25
            + (100 - risk_score) * 0.25
            + context.confidence * 100 * 0.15
        )

        if context.trend == "rising":
            opportunity += 6

        elif context.trend == "falling":
            opportunity -= 8

        if context.data_phase == "preseason":
            opportunity *= 0.90

        return cls._normalize_score(
            round(opportunity)
        )

    @staticmethod
    def _classify_market_state(
        context: DecisionContext,
    ) -> str:
        if (
            context.current_price <= 0
            or context.fantasy_price <= 0
        ):
            return "unknown"

        ratio = (
            context.current_price
            / context.fantasy_price
        )

        if ratio <= 0.25:
            return "reference_gap_very_high"

        if ratio <= 0.50:
            return "reference_gap_high"

        if ratio <= 0.80:
            return "reference_gap_medium"

        if ratio <= 1.20:
            return "reference_aligned"

        return "above_reference"

    @classmethod
    def _calculate_expected_profit(
        cls,
        *,
        context: DecisionContext,
        market_state: str,
    ) -> int:
        if context.current_price <= 0:
            return 0

        positive_increment = max(
            context.price_increment,
            0,
        )

        trend_projection = (
            positive_increment
            * cls.MAX_PROJECTION_DAYS
        )

        fantasy_signal = 0

        if (
            context.fantasy_price > context.current_price
            and market_state
            in {
                "reference_gap_very_high",
                "reference_gap_high",
            }
        ):
            fantasy_gap = (
                context.fantasy_price
                - context.current_price
            )

            fantasy_signal = min(
                round(fantasy_gap * 0.02),
                round(context.current_price * 0.10),
            )

        raw_profit = max(
            trend_projection,
            fantasy_signal,
        )

        if context.trend != "rising":
            raw_profit = min(
                raw_profit,
                round(context.current_price * 0.05),
            )

        if context.data_phase == "preseason":
            confidence_factor = max(
                0.25,
                context.confidence,
            )

            raw_profit = round(
                raw_profit
                * confidence_factor
                * 0.75
            )

        roi_limit = cls._get_maximum_roi(
            context.data_phase
        )

        maximum_profit = round(
            context.current_price
            * roi_limit
            / 100
        )

        return max(
            0,
            min(
                raw_profit,
                maximum_profit,
            ),
        )

    @classmethod
    def _get_maximum_roi(
        cls,
        data_phase: str,
    ) -> float:
        limits = {
            "preseason": cls.MAX_PRESEASON_ROI,
            "early_season": cls.MAX_EARLY_SEASON_ROI,
            "transition": cls.MAX_TRANSITION_ROI,
            "current_season": cls.MAX_CURRENT_SEASON_ROI,
        }

        return limits.get(
            data_phase,
            cls.MAX_PRESEASON_ROI,
        )

    @staticmethod
    def _calculate_expected_roi_percentage(
        *,
        current_price: int,
        expected_profit: int,
    ) -> float:
        if current_price <= 0:
            return 0.0

        return round(
            expected_profit
            / current_price
            * 100,
            2,
        )

    @classmethod
    def _calculate_expected_days(
        cls,
        *,
        context: DecisionContext,
        expected_profit: int,
    ) -> int | None:
        if (
            expected_profit <= 0
            or context.price_increment <= 0
        ):
            return None

        days = round(
            expected_profit
            / context.price_increment
        )

        return max(
            1,
            min(
                days,
                cls.MAX_PROJECTION_DAYS,
            ),
        )

    @classmethod
    def _calculate_priority(
        cls,
        *,
        context: DecisionContext,
        risk_score: int,
        potential_score: int,
        opportunity_score: int,
    ) -> int:
        priority = (
            context.score * 0.30
            + context.confidence * 100 * 0.20
            + potential_score * 0.15
            + opportunity_score * 0.20
            + (100 - risk_score) * 0.15
        )

        if context.data_phase == "preseason":
            priority *= 0.92

        return cls._normalize_score(
            round(priority)
        )

    @staticmethod
    def _classify_decision(
        *,
        context: DecisionContext,
        risk_score: int,
        potential_score: int,
        opportunity_score: int,
        market_state: str,
    ) -> str:
        status = context.status.strip().lower()

        unavailable = status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
        }

        if (
            risk_score >= 80
            and context.score < 50
        ):
            return "sell_now"

        if (
            unavailable
            and context.score < 60
        ):
            return "avoid"

        if (
            context.data_phase != "preseason"
            and context.confidence >= 0.65
            and opportunity_score >= 80
            and potential_score >= 70
            and risk_score <= 40
        ):
            return "buy_now"

        if (
            context.confidence >= 0.50
            and opportunity_score >= 68
            and context.score >= 60
            and risk_score <= 55
        ):
            return "buy"

        if (
            context.score < 35
            or risk_score >= 75
        ):
            return "sell"

        if (
            context.trend == "falling"
            and context.score < 55
        ):
            return "sell"

        if (
            context.trend == "rising"
            and potential_score >= 55
        ):
            return "hold_positive"

        return "hold"

    @staticmethod
    def _calculate_decision_confidence(
        *,
        context: DecisionContext,
        risk_score: int,
    ) -> float:
        confidence = context.confidence

        if context.snapshots_count >= 10:
            confidence += 0.05

        if context.data_phase == "preseason":
            confidence -= 0.05

        if risk_score >= 75:
            confidence -= 0.05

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
    def _build_reasons(
        *,
        context: DecisionContext,
        decision: str,
        risk_score: int,
        potential_score: int,
        opportunity_score: int,
        market_state: str,
        expected_profit: int,
    ) -> list[str]:
        reasons = [
            f"El jugador tiene un score de {context.score}/100.",
            f"El riesgo estimado es {risk_score}/100.",
            f"El potencial estimado es {potential_score}/100.",
            (
                f"La oportunidad global alcanza "
                f"{opportunity_score}/100."
            ),
            (
                "La relación con el precio fantasy se "
                f"clasifica como {market_state}."
            ),
        ]

        if context.trend == "rising":
            reasons.append(
                "El valor presenta una tendencia ascendente."
            )

        elif context.trend == "falling":
            reasons.append(
                "El valor presenta una tendencia descendente."
            )

        if expected_profit > 0:
            reasons.append(
                "La revalorización prudente estimada es "
                f"de {expected_profit:,} €."
            )

        reasons.append(
            f"La decisión resultante es {decision}."
        )

        return reasons

    @staticmethod
    def _build_warnings(
        context: DecisionContext,
    ) -> list[str]:
        warnings: list[str] = []

        status = context.status.strip().lower()

        if status in {
            "injured",
            "lesionado",
            "out",
            "unavailable",
        }:
            warnings.append(
                "El jugador figura como lesionado o "
                "no disponible."
            )

        elif status in {
            "doubt",
            "doubtful",
            "questionable",
        }:
            warnings.append(
                "El jugador se encuentra en duda."
            )

        if context.status_info:
            warnings.append(
                context.status_info
            )

        if context.data_phase == "preseason":
            warnings.append(
                "La recomendación es provisional porque "
                "la temporada actual todavía no ofrece "
                "rendimiento suficiente."
            )

        if context.snapshots_count < 5:
            warnings.append(
                "El histórico disponible todavía es reducido."
            )

        return warnings

    @staticmethod
    def _build_factors(
        *,
        context: DecisionContext,
        risk_score: int,
        potential_score: int,
        opportunity_score: int,
        market_state: str,
    ) -> list[DecisionFactorResponse]:
        return [
            DecisionFactorResponse(
                name="player_score",
                value=context.score,
                impact=(
                    "positive"
                    if context.score >= 60
                    else "negative"
                    if context.score < 40
                    else "neutral"
                ),
                reason=(
                    "Valoración deportiva y económica "
                    "global del jugador."
                ),
            ),
            DecisionFactorResponse(
                name="risk",
                value=risk_score,
                impact=(
                    "negative"
                    if risk_score >= 60
                    else "positive"
                    if risk_score <= 35
                    else "neutral"
                ),
                reason=(
                    "Riesgo combinado de disponibilidad, "
                    "rendimiento y mercado."
                ),
            ),
            DecisionFactorResponse(
                name="potential",
                value=potential_score,
                impact=(
                    "positive"
                    if potential_score >= 60
                    else "negative"
                    if potential_score < 40
                    else "neutral"
                ),
                reason=(
                    "Potencial estimado de rendimiento "
                    "y revalorización."
                ),
            ),
            DecisionFactorResponse(
                name="opportunity",
                value=opportunity_score,
                impact=(
                    "positive"
                    if opportunity_score >= 65
                    else "negative"
                    if opportunity_score < 40
                    else "neutral"
                ),
                reason=(
                    "Calidad global de la oportunidad."
                ),
            ),
            DecisionFactorResponse(
                name="fantasy_reference",
                value=market_state,
                impact="neutral",
                reason=(
                    "El precio fantasy se utiliza como "
                    "referencia secundaria, no como precio "
                    "futuro garantizado."
                ),
            ),
            DecisionFactorResponse(
                name="price_increment",
                value=context.price_increment,
                impact=(
                    "positive"
                    if context.price_increment > 0
                    else "negative"
                    if context.price_increment < 0
                    else "neutral"
                ),
                reason=(
                    "Variación reciente del valor de mercado."
                ),
            ),
            DecisionFactorResponse(
                name="effective_average_points",
                value=context.effective_average_points,
                impact=(
                    "positive"
                    if context.effective_average_points >= 5
                    else "negative"
                    if context.effective_average_points < 3
                    else "neutral"
                ),
                reason=(
                    "Media efectiva ajustada a la fase "
                    "de temporada."
                ),
            ),
        ]

    @staticmethod
    def _build_summary(
        *,
        decision: str,
        market_state: str,
        risk_score: int,
        potential_score: int,
    ) -> str:
        descriptions = {
            "buy_now": (
                "Compra prioritaria con datos suficientemente fiables."
            ),
            "buy": (
                "Compra recomendable si encaja en el presupuesto."
            ),
            "hold_positive": (
                "Mantener: evolución favorable y potencial de mejora."
            ),
            "hold": (
                "Mantener y observar antes de decidir."
            ),
            "sell": (
                "Venta recomendada por riesgo o bajo rendimiento."
            ),
            "sell_now": (
                "Venta prioritaria para limitar posibles pérdidas."
            ),
            "avoid": (
                "Evitar hasta que disminuya el riesgo."
            ),
        }

        base = descriptions.get(
            decision,
            "Decisión pendiente de revisión.",
        )

        return (
            f"{base} Referencia de mercado: {market_state}. "
            f"Riesgo: {risk_score}/100. "
            f"Potencial: {potential_score}/100."
        )

    @staticmethod
    def _classify_level(
        score: int,
    ) -> str:
        if score >= 80:
            return "very_high"

        if score >= 60:
            return "high"

        if score >= 40:
            return "medium"

        if score >= 20:
            return "low"

        return "very_low"

    @staticmethod
    def _normalize_score(
        value: int,
    ) -> int:
        return max(
            0,
            min(
                int(value),
                100,
            ),
        )