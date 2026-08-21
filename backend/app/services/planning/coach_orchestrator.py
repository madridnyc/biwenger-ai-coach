from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.schemas.coach_action import (
    CoachAction,
    CoachActionPrioritizationResponse,
    CoachActionUrgency,
)
from app.schemas.coach_orchestration import (
    CoachOrchestrationResponse,
)
from app.schemas.coach_plan import CoachPlanResponse
from app.schemas.coach_plan_diff import (
    PlanChangeSeverity,
)
from app.schemas.player_decision_aggregation import (
    AggregatedPlayerDecision,
)
from app.services.planning.analysis_planner import (
    AnalysisPlanner,
)
from app.services.planning.coach_action_prioritizer import (
    CoachActionPrioritizer,
)
from app.services.planning.notification_engine import (
    NotificationEngine,
)


class CoachOrchestrator:
    def __init__(self) -> None:
        self.analysis_planner = AnalysisPlanner()
        self.notification_engine = NotificationEngine()
        self.action_prioritizer = CoachActionPrioritizer()

    def build_daily_coach_response(
        self,
        db: Session,
        *,
        league_member_id: int,
        transfer_limit: int = 5,
        exclude_injured: bool = True,
        minimum_severity: PlanChangeSeverity = "medium",
        maximum_actions: int = 10,
    ) -> CoachOrchestrationResponse | None:
        planning_result = (
            self.analysis_planner.run_for_member_with_diff(
                db=db,
                league_member_id=league_member_id,
                transfer_limit=transfer_limit,
                exclude_injured=exclude_injured,
            )
        )

        if planning_result is None:
            return None

        plan = planning_result.plan
        diff = planning_result.diff

        notifications = self.notification_engine.build(
            diff=diff,
            minimum_severity=minimum_severity,
        )

        notification_actions = (
            self.action_prioritizer.prioritize(
                db=db,
                plan=plan,
                notification=notifications,
                maximum_actions=maximum_actions,
            )
        )

        prioritized_actions = self._merge_actions(
            plan=plan,
            notification_actions=notification_actions,
            maximum_actions=maximum_actions,
        )

        return CoachOrchestrationResponse(
            league_member_id=league_member_id,
            generated_at=datetime.now(timezone.utc),
            plan=plan,
            diff=diff,
            notifications=notifications,
            prioritized_actions=prioritized_actions,
            summary=self._build_summary(
                plan=plan,
                actions=prioritized_actions,
            ),
            requires_attention=self._requires_attention(
                actions=prioritized_actions,
            ),
        )

    def _merge_actions(
        self,
        *,
        plan: CoachPlanResponse,
        notification_actions: CoachActionPrioritizationResponse,
        maximum_actions: int,
    ) -> CoachActionPrioritizationResponse:
        all_actions = list(
            notification_actions.top_actions
        )

        all_actions.extend(
            self._build_strategic_action(
                decision=decision
            )
            for decision in plan.strategic_decisions
            if self._should_include_decision(
                decision
            )
        )

        unique_actions = self._remove_duplicates(
            all_actions
        )

        unique_actions.sort(
            key=lambda action: (
                -action.priority_score,
                -action.confidence,
                action.action_type,
                action.title.lower(),
            )
        )

        selected_actions = unique_actions[
            :maximum_actions
        ]

        ranked_actions = [
            action.model_copy(
                update={"rank": index}
            )
            for index, action in enumerate(
                selected_actions,
                start=1,
            )
        ]

        return CoachActionPrioritizationResponse(
            league_member_id=plan.league_member_id,
            actions_count=len(ranked_actions),
            maximum_actions=maximum_actions,
            highest_priority_score=(
                ranked_actions[0].priority_score
                if ranked_actions
                else None
            ),
            top_actions=ranked_actions,
        )

    def _build_strategic_action(
        self,
        *,
        decision: AggregatedPlayerDecision,
    ) -> CoachAction:
        return CoachAction(
            rank=0,
            action_type=(
                f"strategic_{decision.decision}"
            ),
            source="decision_engine",
            title=self._build_decision_title(
                decision
            ),
            instruction=self._build_decision_instruction(
                decision
            ),
            explanation=self._build_decision_explanation(
                decision
            ),
            priority_score=float(decision.priority),
            confidence=decision.confidence,
            expected_impact=(
                self._calculate_expected_impact(
                    decision
                )
            ),
            urgency=self._get_decision_urgency(
                decision
            ),
            player_id=decision.player_id,
            player_name=decision.player_name,
            related_players=[],
        )

    @staticmethod
    def _should_include_decision(
        decision: AggregatedPlayerDecision,
    ) -> bool:
        if decision.decision in {
            "sell_now",
            "sell",
            "avoid",
            "protect",
        }:
            return True

        if (
            decision.decision == "keep"
            and decision.priority >= 65
        ):
            return True

        return False

    @staticmethod
    def _get_decision_urgency(
        decision: AggregatedPlayerDecision,
    ) -> CoachActionUrgency:
        if decision.decision == "sell_now":
            return "critical"

        if decision.decision in {
            "sell",
            "avoid",
        }:
            return "high"

        if decision.decision == "protect":
            return "medium"

        return "low"

    @staticmethod
    def _build_decision_title(
        decision: AggregatedPlayerDecision,
    ) -> str:
        titles = {
            "protect": (
                f"Proteger a {decision.player_name}"
            ),
            "keep": (
                f"Mantener a {decision.player_name}"
            ),
            "monitor": (
                f"Observar a {decision.player_name}"
            ),
            "sell": (
                f"Vender a {decision.player_name}"
            ),
            "sell_now": (
                f"Vender urgentemente a "
                f"{decision.player_name}"
            ),
            "avoid": (
                f"Reducir riesgo con "
                f"{decision.player_name}"
            ),
        }

        return titles.get(
            decision.decision,
            f"Revisar a {decision.player_name}",
        )

    @staticmethod
    def _build_decision_instruction(
        decision: AggregatedPlayerDecision,
    ) -> str:
        instructions = {
            "protect": (
                "Mantén al jugador y evita aceptar ofertas "
                "bajas mientras conserve su tendencia."
            ),
            "keep": (
                "Mantén al jugador en la plantilla."
            ),
            "monitor": (
                "Observa su evolución antes de venderlo "
                "o declararlo intransferible."
            ),
            "sell": (
                "Pon al jugador en venta o estudia una "
                "operación de mejora."
            ),
            "sell_now": (
                "Prioriza su venta para limitar posibles "
                "pérdidas."
            ),
            "avoid": (
                "Evita depender de este jugador hasta que "
                "mejore su disponibilidad."
            ),
        }

        return instructions.get(
            decision.decision,
            "Revisa manualmente la situación del jugador.",
        )

    @staticmethod
    def _build_decision_explanation(
        decision: AggregatedPlayerDecision,
    ) -> str:
        parts = [
            decision.summary,
            f"Score: {decision.score}/100.",
            f"Riesgo: {decision.risk_score}/100.",
            (
                f"Potencial: "
                f"{decision.potential_score}/100."
            ),
            (
                f"Oportunidad: "
                f"{decision.opportunity_score}/100."
            ),
        ]

        if decision.expected_profit > 0:
            parts.append(
                "Revalorización prudente estimada: "
                f"{decision.expected_profit:,} €."
            )

        if decision.warnings:
            parts.append(
                "Advertencias: "
                + " ".join(decision.warnings)
            )

        return " ".join(parts)

    @staticmethod
    def _calculate_expected_impact(
        decision: AggregatedPlayerDecision,
    ) -> float:
        if decision.decision in {
            "sell",
            "sell_now",
            "avoid",
        }:
            raw_impact = (
                decision.risk_score
                - decision.opportunity_score
            ) / 5

        else:
            raw_impact = (
                decision.opportunity_score
                - decision.risk_score
            ) / 5

        return round(
            max(
                -20.0,
                min(
                    20.0,
                    raw_impact,
                ),
            ),
            2,
        )

    @staticmethod
    def _remove_duplicates(
        actions: list[CoachAction],
    ) -> list[CoachAction]:
        unique_actions: list[CoachAction] = []
        seen_keys: set[
            tuple[str, int | None]
        ] = set()

        for action in actions:
            key = (
                action.action_type,
                action.player_id,
            )

            if key in seen_keys:
                continue

            seen_keys.add(key)
            unique_actions.append(action)

        return unique_actions

    @staticmethod
    def _requires_attention(
        *,
        actions: CoachActionPrioritizationResponse,
    ) -> bool:
        return any(
            action.urgency in {
                "high",
                "critical",
            }
            for action in actions.top_actions
        )

    @staticmethod
    def _build_summary(
        *,
        plan: CoachPlanResponse,
        actions: CoachActionPrioritizationResponse,
    ) -> str:
        if not actions.top_actions:
            return (
                "El plan actual no requiere acciones "
                "prioritarias."
            )

        critical_count = sum(
            action.urgency == "critical"
            for action in actions.top_actions
        )

        high_count = sum(
            action.urgency == "high"
            for action in actions.top_actions
        )

        parts = [
            (
                f"El entrenador ha seleccionado "
                f"{actions.actions_count} acción(es) "
                f"prioritaria(s)."
            )
        ]

        if critical_count:
            parts.append(
                f"Hay {critical_count} acción(es) críticas."
            )

        if high_count:
            parts.append(
                f"Hay {high_count} acción(es) de prioridad alta."
            )

        parts.append(
            f"La formación recomendada es "
            f"{plan.formation or 'ninguna'}."
        )

        parts.append(
            f"La confianza general del plan es "
            f"{round(plan.confidence * 100)} %."
        )

        return " ".join(parts)