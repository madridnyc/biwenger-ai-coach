from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.league_member import LeagueMember
from app.schemas.player_decision import PlayerDecisionResponse
from app.schemas.player_decision_aggregation import (
    AggregatedPlayerDecision,
    PlayerDecisionAggregationResponse,
)
from app.services.decision_engine.decision_engine_service import (
    FootballDecisionEngineService,
)


class PlayerDecisionAggregator:
    PROTECT_DECISIONS = {
        "protect",
    }

    KEEP_DECISIONS = {
        "keep",
    }

    MONITOR_DECISIONS = {
        "monitor",
    }

    SELL_DECISIONS = {
        "sell",
        "sell_now",
        "avoid",
    }

    def __init__(self) -> None:
        self.decision_engine = (
            FootballDecisionEngineService()
        )

    def aggregate_for_member(
        self,
        db: Session,
        *,
        league_member_id: int,
        maximum_decisions: int = 10,
    ) -> PlayerDecisionAggregationResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        decisions: list[
            AggregatedPlayerDecision
        ] = []

        squad_entries = sorted(
            league_member.squad_players,
            key=lambda entry: (
                entry.player.name.lower(),
                entry.player_id,
            ),
        )

        for squad_entry in squad_entries:
            raw_decision = (
                self.decision_engine.get_player_decision(
                    db=db,
                    player_id=squad_entry.player_id,
                )
            )

            if raw_decision is None:
                continue

            owned_decision = (
                self._classify_owned_player(
                    raw_decision
                )
            )

            decisions.append(
                AggregatedPlayerDecision(
                    player_id=raw_decision.player_id,
                    player_name=raw_decision.player_name,
                    decision=owned_decision,
                    priority=raw_decision.priority,
                    score=raw_decision.score,
                    grade=raw_decision.grade,
                    confidence=raw_decision.confidence,
                    risk_score=raw_decision.risk_score,
                    potential_score=(
                        raw_decision.potential_score
                    ),
                    opportunity_score=(
                        raw_decision.opportunity_score
                    ),
                    market_state=(
                        raw_decision.market_state
                    ),
                    expected_profit=(
                        raw_decision.expected_profit
                    ),
                    expected_roi_percentage=(
                        raw_decision
                        .expected_roi_percentage
                    ),
                    expected_days=(
                        raw_decision.expected_days
                    ),
                    summary=self._build_owned_summary(
                        player_name=(
                            raw_decision.player_name
                        ),
                        decision=owned_decision,
                        score=raw_decision.score,
                        risk_score=(
                            raw_decision.risk_score
                        ),
                        potential_score=(
                            raw_decision.potential_score
                        ),
                        data_phase=(
                            raw_decision.data_phase
                        ),
                    ),
                    warnings=raw_decision.warnings,
                )
            )

        decisions.sort(
            key=lambda item: (
                self._decision_order(
                    item.decision
                ),
                -item.priority,
                -item.confidence,
                -item.opportunity_score,
                item.player_name.lower(),
            )
        )

        protect_decisions_count = sum(
            decision.decision
            in self.PROTECT_DECISIONS
            for decision in decisions
        )

        keep_decisions_count = sum(
            decision.decision
            in self.KEEP_DECISIONS
            for decision in decisions
        )

        monitor_decisions_count = sum(
            decision.decision
            in self.MONITOR_DECISIONS
            for decision in decisions
        )

        sell_decisions_count = sum(
            decision.decision
            in self.SELL_DECISIONS
            for decision in decisions
        )

        average_confidence = (
            self._calculate_average_confidence(
                decisions
            )
        )

        return PlayerDecisionAggregationResponse(
            league_member_id=league_member.id,
            generated_at=datetime.now(
                timezone.utc
            ),
            decisions_count=len(decisions),
            buy_decisions_count=(
                protect_decisions_count
                + keep_decisions_count
            ),
            hold_decisions_count=(
                monitor_decisions_count
            ),
            sell_decisions_count=(
                sell_decisions_count
            ),
            highest_priority=(
                max(
                    (
                        decision.priority
                        for decision in decisions
                    ),
                    default=None,
                )
            ),
            average_confidence=average_confidence,
            top_decisions=self._get_top_decisions(
                decisions=decisions,
                maximum_decisions=(
                    maximum_decisions
                ),
            ),
            all_decisions=decisions,
        )

    @classmethod
    def _classify_owned_player(
        cls,
        decision: PlayerDecisionResponse,
    ) -> str:
        """
        Clasifica un jugador que ya pertenece a la plantilla.

        En pretemporada se evita recomendar una venta por
        falta de histórico salvo que existan señales claramente
        negativas.
        """

        score = decision.score
        risk = decision.risk_score
        potential = decision.potential_score
        opportunity = decision.opportunity_score
        confidence = decision.confidence
        data_phase = decision.data_phase

        is_preseason = (
            data_phase == "preseason"
        )

        # Venta prioritaria:
        # solo situaciones realmente graves.
        if (
            score < 20
            or risk >= 85
        ):
            return "sell_now"

        # Jugador de riesgo elevado:
        # se reduce la dependencia deportiva, pero no se
        # recomienda automáticamente venderlo.
        if (
            risk >= 75
            and score >= 40
        ):
            return "avoid"

        # Protección:
        # jugadores de alta valoración, riesgo muy controlado
        # y potencial claramente positivo.
        if (
            score >= 60
            and risk <= 30
            and potential >= 60
        ):
            return "protect"

        # Mantener:
        # jugadores sólidos que todavía no alcanzan el nivel
        # de protección.
        if (
            score >= 55
            and risk <= 45
            and potential >= 50
        ):
            return "keep"

        # Venta clara por valoración insuficiente.
        if score < 40:
            return "sell"

        # Venta por combinación de baja valoración y
        # potencial muy reducido.
        if (
            score < 50
            and potential < 25
        ):
            return "sell"

        # En pretemporada no vendemos automáticamente a un
        # jugador con score razonable únicamente por falta de
        # histórico o confianza.
        if is_preseason:
            if (
                score >= 50
                and risk < 75
            ):
                return "monitor"

            if (
                potential >= 25
                and risk < 70
            ):
                return "monitor"

        # Mantener jugadores con rendimiento razonable y
        # riesgo controlado aunque el potencial sea moderado.
        if (
            score >= 50
            and risk <= 50
        ):
            return "keep"

        # Venta moderada cuando el riesgo supera claramente
        # a la oportunidad y el potencial es bajo.
        if (
            risk >= 65
            and potential < 30
            and opportunity < 50
            and confidence >= 0.50
        ):
            return "sell"

        return "monitor"

    @staticmethod
    def _get_top_decisions(
        *,
        decisions: list[
            AggregatedPlayerDecision
        ],
        maximum_decisions: int,
    ) -> list[AggregatedPlayerDecision]:
        """
        Selecciona las decisiones más relevantes sin llenar
        el plan únicamente con jugadores protegidos.
        """

        actionable = [
            decision
            for decision in decisions
            if decision.decision
            in {
                "sell_now",
                "avoid",
                "sell",
                "protect",
                "keep",
            }
        ]

        actionable.sort(
            key=lambda item: (
                PlayerDecisionAggregator
                ._decision_order(
                    item.decision
                ),
                -item.priority,
                -item.confidence,
                item.player_name.lower(),
            )
        )

        return actionable[
            :maximum_decisions
        ]

    @staticmethod
    def _decision_order(
        decision: str,
    ) -> int:
        order = {
            "sell_now": 0,
            "avoid": 1,
            "sell": 2,
            "protect": 3,
            "keep": 4,
            "monitor": 5,
        }

        return order.get(
            decision,
            99,
        )

    @staticmethod
    def _build_owned_summary(
        *,
        player_name: str,
        decision: str,
        score: int,
        risk_score: int,
        potential_score: int,
        data_phase: str,
    ) -> str:
        summaries = {
            "protect": (
                f"Protege a {player_name}: combina una "
                "valoración alta, riesgo controlado y buen "
                "potencial."
            ),
            "keep": (
                f"Mantén a {player_name}: ofrece una base "
                "sólida para la plantilla."
            ),
            "monitor": (
                f"Observa a {player_name} antes de tomar "
                "una decisión definitiva."
            ),
            "sell": (
                f"Valora vender a {player_name}: su "
                "aportación estratégica actual es limitada."
            ),
            "sell_now": (
                f"Prioriza la venta de {player_name}: el "
                "riesgo o la baja valoración requieren una "
                "actuación rápida."
            ),
            "avoid": (
                f"Reduce la dependencia deportiva de "
                f"{player_name} mientras continúe su riesgo."
            ),
        }

        base = summaries.get(
            decision,
            f"Revisa la situación de {player_name}.",
        )

        phase_message = ""

        if data_phase == "preseason":
            phase_message = (
                " La valoración es provisional porque "
                "todavía estamos en pretemporada."
            )

        return (
            f"{base} Score: {score}/100. "
            f"Riesgo: {risk_score}/100. "
            f"Potencial: {potential_score}/100."
            f"{phase_message}"
        )

    @staticmethod
    def _calculate_average_confidence(
        decisions: list[
            AggregatedPlayerDecision
        ],
    ) -> float:
        if not decisions:
            return 0.0

        total_confidence = sum(
            decision.confidence
            for decision in decisions
        )

        return round(
            total_confidence / len(decisions),
            2,
        )