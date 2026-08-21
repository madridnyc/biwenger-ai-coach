from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.league_member import (
    LeagueMember,
)
from app.schemas.ai_coach import (
    AICoachConclusionResponse,
    AICoachEvidenceResponse,
)
from app.schemas.ai_coach_reasoning import (
    AICoachConclusion,
    AICoachReasoningResult,
)
from app.schemas.proactive_coach import (
    ProactiveCoachBriefResponse,
)
from app.services.ai_coach.reasoning_engine import (
    AICoachReasoningEngine,
)
from app.services.ai_coach.tools import (
    AICoachToolRegistry,
    AICoachToolResult,
)


class ProactiveCoachService:
    def __init__(self) -> None:
        self.tool_registry = (
            AICoachToolRegistry()
        )

        self.reasoning_engine = (
            AICoachReasoningEngine()
        )

    def build_brief(
        self,
        db: Session,
        *,
        league_member_id: int,
        maximum_actions: int = 5,
    ) -> ProactiveCoachBriefResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        tool_results = self._execute_tools(
            db=db,
            league_member_id=league_member_id,
        )

        reasoning = (
            self.reasoning_engine.reason(
                intent="daily_plan",
                tool_results=tool_results,
            )
        )

        conclusions = (
            reasoning.conclusions[
                :maximum_actions
            ]
        )

        action_responses = [
            self._build_conclusion_response(
                conclusion
            )
            for conclusion in conclusions
        ]

        primary_action = (
            action_responses[0]
            if action_responses
            else None
        )

        headline = self._build_headline(
            reasoning=reasoning,
            primary_action=primary_action,
        )

        summary = self._build_summary(
            reasoning=reasoning,
            actions=action_responses,
        )

        warnings = self._collect_warnings(
            reasoning=reasoning,
            tool_results=tool_results,
        )

        related_player_ids = (
            self._collect_related_player_ids(
                reasoning=reasoning,
                tool_results=tool_results,
            )
        )

        return ProactiveCoachBriefResponse(
            league_member_id=(
                league_member_id
            ),
            generated_at=datetime.now(
                timezone.utc
            ),
            headline=headline,
            summary=summary,
            requires_attention=(
                reasoning.requires_attention
            ),
            overall_confidence=(
                reasoning.overall_confidence
            ),
            primary_action=primary_action,
            actions=action_responses,
            tools_used=list(
                dict.fromkeys(
                    reasoning.tools_used
                )
            ),
            related_player_ids=(
                related_player_ids
            ),
            warnings=warnings,
        )

    def _execute_tools(
        self,
        db: Session,
        *,
        league_member_id: int,
    ) -> list[AICoachToolResult]:
        tool_calls = [
            (
                "planning",
                {
                    "transfer_limit": 5,
                    "maximum_actions": 10,
                    "exclude_injured": True,
                },
            ),
            (
                "transfers",
                {
                    "limit": 10,
                    "same_position_only": True,
                },
            ),
            (
                "finance",
                {},
            ),
        ]

        results: list[
            AICoachToolResult
        ] = []

        for tool_name, arguments in tool_calls:
            tool = self.tool_registry.require(
                tool_name
            )

            result = tool.execute(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                arguments=arguments,
            )

            results.append(
                result
            )

        return results

    @staticmethod
    def _build_conclusion_response(
        conclusion: AICoachConclusion,
    ) -> AICoachConclusionResponse:
        evidence = [
            AICoachEvidenceResponse(
                source=item.source,
                description=item.description,
                value=item.value,
                weight=item.weight,
            )
            for item in conclusion.evidence
        ]

        return AICoachConclusionResponse(
            conclusion_type=(
                conclusion.conclusion_type
            ),
            title=conclusion.title,
            recommendation=(
                conclusion.recommendation
            ),
            explanation=(
                conclusion.explanation
            ),
            priority=conclusion.priority,
            priority_score=(
                conclusion.priority_score
            ),
            confidence=(
                conclusion.confidence
            ),
            expected_impact=(
                conclusion.expected_impact
            ),
            player_ids=list(
                conclusion.player_ids
            ),
            evidence=evidence,
            warnings=list(
                conclusion.warnings
            ),
        )

    @staticmethod
    def _build_headline(
        *,
        reasoning: AICoachReasoningResult,
        primary_action: (
            AICoachConclusionResponse | None
        ),
    ) -> str:
        if primary_action is None:
            return (
                "No hay acciones prioritarias "
                "para hoy."
            )

        if primary_action.priority == "critical":
            return (
                "Hay una acción crítica que "
                "deberías revisar hoy."
            )

        if primary_action.priority == "high":
            return (
                "He detectado una oportunidad "
                "importante para mejorar tu equipo."
            )

        if reasoning.requires_attention:
            return (
                "Tu plan necesita una revisión "
                "antes de la jornada."
            )

        return (
            "Tu equipo está preparado, aunque "
            "hay algunas mejoras recomendadas."
        )

    @staticmethod
    def _build_summary(
        *,
        reasoning: AICoachReasoningResult,
        actions: list[
            AICoachConclusionResponse
        ],
    ) -> str:
        if not actions:
            return (
                "No he detectado cambios urgentes. "
                "Puedes mantener el plan actual "
                "y revisar el mercado más adelante."
            )

        primary = actions[0]

        parts = [
            (
                "Mi principal recomendación es: "
                f"{primary.recommendation}"
            ),
            (
                "Prioridad: "
                f"{primary.priority}."
            ),
            (
                "Confianza: "
                f"{round(
                    primary.confidence * 100
                )} %."
            ),
        ]

        if primary.expected_impact != 0:
            impact_prefix = (
                "+"
                if primary.expected_impact > 0
                else ""
            )

            parts.append(
                "Impacto esperado: "
                f"{impact_prefix}"
                f"{primary.expected_impact:.2f}."
            )

        secondary_count = max(
            0,
            len(actions) - 1,
        )

        if secondary_count > 0:
            parts.append(
                "Además, existen "
                f"{secondary_count} acción(es) "
                "secundaria(s) recomendada(s)."
            )

        if reasoning.requires_attention:
            parts.append(
                "El plan requiere atención "
                "antes de cerrar la jornada."
            )

        return " ".join(
            parts
        )

    @staticmethod
    def _collect_warnings(
        *,
        reasoning: AICoachReasoningResult,
        tool_results: list[
            AICoachToolResult
        ],
    ) -> list[str]:
        warnings: list[str] = []

        warnings.extend(
            reasoning.warnings
        )

        for conclusion in (
            reasoning.conclusions
        ):
            warnings.extend(
                conclusion.warnings
            )

        for result in tool_results:
            warnings.extend(
                result.warnings
            )

            if not result.success:
                warnings.append(
                    result.summary
                )

        normalized = [
            warning.strip()
            for warning in warnings
            if isinstance(
                warning,
                str,
            )
            and warning.strip()
        ]

        return list(
            dict.fromkeys(
                normalized
            )
        )

    @staticmethod
    def _collect_related_player_ids(
        *,
        reasoning: AICoachReasoningResult,
        tool_results: list[
            AICoachToolResult
        ],
    ) -> list[int]:
        player_ids: list[int] = []

        player_ids.extend(
            reasoning.related_player_ids
        )

        for conclusion in (
            reasoning.conclusions
        ):
            player_ids.extend(
                conclusion.player_ids
            )

        for result in tool_results:
            player_ids.extend(
                result.related_player_ids
            )

        valid_ids = [
            player_id
            for player_id in player_ids
            if isinstance(
                player_id,
                int,
            )
            and player_id > 0
        ]

        return list(
            dict.fromkeys(
                valid_ids
            )
        )