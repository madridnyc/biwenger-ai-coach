from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.services.ai_coach.tools.base import (
    AICoachTool,
    AICoachToolResult,
)
from app.services.planning.coach_orchestrator import (
    CoachOrchestrator,
)


class PlanningTool(AICoachTool):
    name = "planning"

    description = (
        "Obtiene el plan diario, el once recomendado, "
        "el capitán, el goleador, las acciones prioritarias "
        "y los riesgos de la plantilla."
    )

    def __init__(self) -> None:
        self.orchestrator = CoachOrchestrator()

    def execute(
        self,
        db: Session,
        *,
        league_member_id: int,
        arguments: dict[str, Any] | None = None,
    ) -> AICoachToolResult:
        options = arguments or {}

        transfer_limit = self._safe_integer(
            options.get("transfer_limit"),
            default=5,
            minimum=1,
            maximum=20,
        )

        maximum_actions = self._safe_integer(
            options.get("maximum_actions"),
            default=10,
            minimum=1,
            maximum=30,
        )

        exclude_injured = bool(
            options.get(
                "exclude_injured",
                True,
            )
        )

        result = (
            self.orchestrator
            .build_daily_coach_response(
                db=db,
                league_member_id=league_member_id,
                transfer_limit=transfer_limit,
                exclude_injured=exclude_injured,
                minimum_severity="medium",
                maximum_actions=maximum_actions,
            )
        )

        if result is None:
            return AICoachToolResult(
                tool_name=self.name,
                success=False,
                summary=(
                    "No se pudo generar el plan diario."
                ),
                warnings=[
                    "No se encontró el miembro de liga "
                    "o no existen datos suficientes.",
                ],
            )

        plan = result.plan

        related_player_ids: list[int] = [
            player.player_id
            for player in plan.starting_lineup
        ]

        if plan.captain is not None:
            related_player_ids.append(
                plan.captain.player_id
            )

        if plan.goalscorer is not None:
            related_player_ids.append(
                plan.goalscorer.player_id
            )

        actions = [
            {
                "rank": action.rank,
                "action_type": action.action_type,
                "title": action.title,
                "instruction": action.instruction,
                "explanation": action.explanation,
                "priority_score": (
                    action.priority_score
                ),
                "confidence": action.confidence,
                "expected_impact": (
                    action.expected_impact
                ),
                "urgency": action.urgency,
                "player_id": action.player_id,
                "player_name": action.player_name,
            }
            for action in (
                result
                .prioritized_actions
                .top_actions
            )
        ]

        lineup = [
            {
                "player_id": player.player_id,
                "player_name": player.player_name,
                "position": player.position,
                "score": player.score,
                "grade": player.grade,
            }
            for player in plan.starting_lineup
        ]

        captain = None

        if plan.captain is not None:
            captain = {
                "player_id": plan.captain.player_id,
                "player_name": (
                    plan.captain.player_name
                ),
                "next_fixture_points": (
                    plan.captain
                    .next_fixture_points
                ),
                "expected_minutes": (
                    plan.captain.expected_minutes
                ),
                "starting_probability": (
                    plan.captain
                    .starting_probability
                ),
                "confidence": (
                    plan.captain
                    .prediction_confidence
                ),
            }

        goalscorer = None

        if plan.goalscorer is not None:
            goalscorer = {
                "player_id": (
                    plan.goalscorer.player_id
                ),
                "player_name": (
                    plan.goalscorer.player_name
                ),
                "next_fixture_points": (
                    plan.goalscorer
                    .next_fixture_points
                ),
                "expected_minutes": (
                    plan.goalscorer
                    .expected_minutes
                ),
                "starting_probability": (
                    plan.goalscorer
                    .starting_probability
                ),
                "opponent_name": (
                    plan.goalscorer.opponent_name
                ),
            }

        warnings = list(
            getattr(
                plan,
                "warnings",
                [],
            )
        )

        return AICoachToolResult(
            tool_name=self.name,
            success=True,
            summary=result.summary,
            data={
                "formation": plan.formation,
                "expected_points": (
                    plan.expected_points
                ),
                "confidence": plan.confidence,
                "complete_lineup": (
                    plan.complete_lineup
                ),
                "lineup": lineup,
                "captain": captain,
                "goalscorer": goalscorer,
                "actions": actions,
                "requires_attention": (
                    result.requires_attention
                ),
            },
            related_player_ids=list(
                dict.fromkeys(
                    related_player_ids
                )
            ),
            warnings=warnings,
        )

    @staticmethod
    def _safe_integer(
        value: Any,
        *,
        default: int,
        minimum: int,
        maximum: int,
    ) -> int:
        try:
            parsed = int(value)

        except (
            TypeError,
            ValueError,
        ):
            return default

        return max(
            minimum,
            min(
                maximum,
                parsed,
            ),
        )