from __future__ import annotations

from typing import Any

from app.schemas.ai_coach_reasoning import (
    AICoachConclusion,
    AICoachReasoningResult,
)
from app.services.ai_coach.tools import (
    AICoachToolResult,
)


class AICoachResponseComposer:
    POSITION_NAMES = {
        "goalkeeper": "portero",
        "defender": "defensa",
        "midfielder": "centrocampista",
        "forward": "delantero",
    }

    PRIORITY_NAMES = {
        "low": "baja",
        "medium": "media",
        "high": "alta",
        "critical": "crítica",
    }

    def compose(
        self,
        *,
        intent: str,
        tool_results: list[AICoachToolResult],
        reasoning: AICoachReasoningResult,
    ) -> str:
        successful_results = [
            result
            for result in tool_results
            if result.success
        ]

        if intent == "help":
            return self._build_help_response()

        if not successful_results:
            return (
                "No he podido completar el análisis. "
                "Comprueba que la plantilla y el mercado "
                "están sincronizados."
            )

        results_by_name = {
            result.tool_name: result
            for result in successful_results
        }

        if intent == "lineup":
            planning_result = results_by_name.get(
                "planning"
            )

            if planning_result is not None:
                return self._build_lineup_response(
                    result=planning_result,
                    reasoning=reasoning,
                )

        if intent == "captain":
            planning_result = results_by_name.get(
                "planning"
            )

            if planning_result is not None:
                return self._build_captain_response(
                    result=planning_result,
                    reasoning=reasoning,
                )

        if intent == "goalscorer":
            planning_result = results_by_name.get(
                "planning"
            )

            if planning_result is not None:
                return self._build_goalscorer_response(
                    result=planning_result,
                    reasoning=reasoning,
                )

        if intent == "balance":
            finance_result = results_by_name.get(
                "finance"
            )

            if finance_result is not None:
                return self._build_balance_response(
                    result=finance_result,
                    reasoning=reasoning,
                )

        if intent == "transfers":
            return self._build_reasoning_response(
                reasoning=reasoning,
                heading=(
                    "Estas son mis mejores "
                    "recomendaciones de mercado."
                ),
                allowed_types={
                    "execute_transfer",
                    "buy_player",
                    "sell_player",
                    "avoid_transfer",
                    "preserve_balance",
                },
                maximum_conclusions=5,
            )

        if intent == "sell":
            return self._build_reasoning_response(
                reasoning=reasoning,
                heading=(
                    "Estas son las salidas que "
                    "consideraría primero."
                ),
                allowed_types={
                    "sell_player",
                    "execute_transfer",
                    "preserve_balance",
                    "avoid_transfer",
                },
                maximum_conclusions=5,
            )

        if intent == "risks":
            return self._build_reasoning_response(
                reasoning=reasoning,
                heading=(
                    "Estos son los principales riesgos "
                    "que he detectado."
                ),
                allowed_types={
                    "review_risk",
                    "change_lineup",
                    "sell_player",
                    "preserve_balance",
                    "avoid_transfer",
                },
                maximum_conclusions=6,
                prioritize_warnings=True,
            )

        if intent == "daily_plan":
            return self._build_daily_plan_response(
                reasoning=reasoning,
                results_by_name=results_by_name,
            )

        return self._build_reasoning_response(
            reasoning=reasoning,
            heading=(
                "Este es el análisis más relevante "
                "para tu pregunta."
            ),
            maximum_conclusions=5,
        )

    def _build_daily_plan_response(
        self,
        *,
        reasoning: AICoachReasoningResult,
        results_by_name: dict[
            str,
            AICoachToolResult,
        ],
    ) -> str:
        planning_result = results_by_name.get(
            "planning"
        )

        parts = [
            "Este es mi plan recomendado para hoy."
        ]

        if planning_result is not None:
            data = planning_result.data

            formation = data.get(
                "formation"
            )

            expected_points = data.get(
                "expected_points"
            )

            confidence = data.get(
                "confidence"
            )

            if formation:
                parts.append(
                    f"Formación recomendada: {formation}."
                )

            if expected_points is not None:
                parts.append(
                    "Puntos esperados: "
                    f"{expected_points}."
                )

            if confidence is not None:
                parts.append(
                    "Confianza del plan: "
                    f"{self._format_percentage(confidence)}."
                )

            captain = self._mapping(
                data.get(
                    "captain"
                )
            )

            if captain:
                parts.append(
                    "Capitán recomendado: "
                    f"{captain.get('player_name')}."
                )

            goalscorer = self._mapping(
                data.get(
                    "goalscorer"
                )
            )

            if goalscorer:
                parts.append(
                    "Goleador recomendado: "
                    f"{goalscorer.get('player_name')}."
                )

        strategic_text = (
            self._build_reasoning_response(
                reasoning=reasoning,
                heading="Prioridades estratégicas:",
                maximum_conclusions=5,
                include_summary=False,
            )
        )

        if strategic_text:
            parts.extend(
                [
                    "",
                    strategic_text,
                ]
            )

        return "\n".join(
            parts
        )

    def _build_lineup_response(
        self,
        *,
        result: AICoachToolResult,
        reasoning: AICoachReasoningResult,
    ) -> str:
        data = result.data

        parts = [
            (
                "El once recomendado utiliza una formación "
                f"{data.get('formation') or 'sin definir'}."
            ),
            "",
        ]

        lineup = data.get(
            "lineup",
            [],
        )

        if isinstance(
            lineup,
            list,
        ):
            for player in lineup:
                if not isinstance(
                    player,
                    dict,
                ):
                    continue

                position = str(
                    player.get(
                        "position",
                        "unknown",
                    )
                )

                parts.append(
                    "- "
                    f"{player.get('player_name')}: "
                    f"{self.POSITION_NAMES.get(position, position)}, "
                    f"score {player.get('score', 0)}/100."
                )

        parts.extend(
            [
                "",
                (
                    "Puntos esperados: "
                    f"{data.get('expected_points', 0)}."
                ),
                (
                    "Confianza: "
                    f"{self._format_percentage(
                        data.get('confidence')
                    )}."
                ),
            ]
        )

        relevant_conclusions = [
            conclusion
            for conclusion in reasoning.conclusions
            if conclusion.conclusion_type
            in {
                "maintain_plan",
                "change_lineup",
                "review_risk",
            }
        ]

        if relevant_conclusions:
            parts.extend(
                [
                    "",
                    "Valoración estratégica:",
                ]
            )

            for conclusion in relevant_conclusions[:3]:
                parts.append(
                    self._format_conclusion(
                        conclusion
                    )
                )

        return "\n".join(
            parts
        )

    def _build_captain_response(
        self,
        *,
        result: AICoachToolResult,
        reasoning: AICoachReasoningResult,
    ) -> str:
        captain = self._mapping(
            result.data.get(
                "captain"
            )
        )

        if not captain:
            return (
                "No existe un capitán recomendado."
            )

        parts = [
            (
                "Mi capitán recomendado es "
                f"{captain.get('player_name')}."
            ),
            (
                "Puntos previstos: "
                f"{captain.get(
                    'next_fixture_points',
                    0,
                )}."
            ),
            (
                "Probabilidad de titularidad: "
                f"{self._format_percentage(
                    captain.get(
                        'starting_probability'
                    )
                )}."
            ),
            (
                "Minutos esperados: "
                f"{captain.get(
                    'expected_minutes',
                    0,
                )}."
            ),
            (
                "Confianza de la predicción: "
                f"{self._format_percentage(
                    captain.get('confidence')
                )}."
            ),
        ]

        matching_conclusions = (
            self._find_player_conclusions(
                reasoning=reasoning,
                player_id=self._safe_integer(
                    captain.get(
                        "player_id"
                    ),
                    default=0,
                ),
            )
        )

        if matching_conclusions:
            parts.extend(
                [
                    "",
                    "Valoración estratégica:",
                    self._format_conclusion(
                        matching_conclusions[0]
                    ),
                ]
            )

        return "\n".join(
            parts
        )

    def _build_goalscorer_response(
        self,
        *,
        result: AICoachToolResult,
        reasoning: AICoachReasoningResult,
    ) -> str:
        goalscorer = self._mapping(
            result.data.get(
                "goalscorer"
            )
        )

        if not goalscorer:
            return (
                "No existe un goleador recomendado."
            )

        parts = [
            (
                "Mi goleador recomendado es "
                f"{goalscorer.get('player_name')}."
            ),
            (
                "Puntos previstos: "
                f"{goalscorer.get(
                    'next_fixture_points',
                    0,
                )}."
            ),
            (
                "Probabilidad de titularidad: "
                f"{self._format_percentage(
                    goalscorer.get(
                        'starting_probability'
                    )
                )}."
            ),
            (
                "Minutos esperados: "
                f"{goalscorer.get(
                    'expected_minutes',
                    0,
                )}."
            ),
            (
                "Rival: "
                f"{goalscorer.get('opponent_name')
                   or 'no disponible'}."
            ),
        ]

        matching_conclusions = (
            self._find_player_conclusions(
                reasoning=reasoning,
                player_id=self._safe_integer(
                    goalscorer.get(
                        "player_id"
                    ),
                    default=0,
                ),
            )
        )

        if matching_conclusions:
            parts.extend(
                [
                    "",
                    "Valoración estratégica:",
                    self._format_conclusion(
                        matching_conclusions[0]
                    ),
                ]
            )

        return "\n".join(
            parts
        )

    def _build_balance_response(
        self,
        *,
        result: AICoachToolResult,
        reasoning: AICoachReasoningResult,
    ) -> str:
        parts = [
            result.summary
        ]

        financial_conclusions = [
            conclusion
            for conclusion in reasoning.conclusions
            if conclusion.conclusion_type
            in {
                "preserve_balance",
                "general_advice",
                "avoid_transfer",
                "execute_transfer",
            }
        ]

        if financial_conclusions:
            parts.extend(
                [
                    "",
                    "Recomendación económica:",
                    self._format_conclusion(
                        financial_conclusions[0]
                    ),
                ]
            )

        return "\n".join(
            parts
        )

    def _build_reasoning_response(
        self,
        *,
        reasoning: AICoachReasoningResult,
        heading: str,
        allowed_types: set[str] | None = None,
        maximum_conclusions: int = 5,
        include_summary: bool = True,
        prioritize_warnings: bool = False,
    ) -> str:
        conclusions = list(
            reasoning.conclusions
        )

        if allowed_types is not None:
            conclusions = [
                conclusion
                for conclusion in conclusions
                if conclusion.conclusion_type
                in allowed_types
            ]

        if prioritize_warnings:
            conclusions.sort(
                key=lambda conclusion: (
                    conclusion.priority
                    not in {
                        "critical",
                        "high",
                    },
                    -conclusion.priority_score,
                    -conclusion.confidence,
                )
            )

        conclusions = conclusions[
            :maximum_conclusions
        ]

        parts: list[str] = []

        if include_summary:
            parts.append(
                heading
            )

        if not conclusions:
            if reasoning.summary:
                parts.append(
                    reasoning.summary
                )

            if reasoning.warnings:
                parts.append(
                    "Advertencias:"
                )

                for warning in reasoning.warnings:
                    parts.append(
                        f"- {warning}"
                    )

            return "\n".join(
                parts
            )

        if not include_summary:
            parts.append(
                heading
            )

        for index, conclusion in enumerate(
            conclusions,
            start=1,
        ):
            parts.append(
                self._format_conclusion(
                    conclusion,
                    index=index,
                )
            )

        parts.extend(
            [
                "",
                (
                    "Confianza general del análisis: "
                    f"{self._format_percentage(
                        reasoning.overall_confidence
                    )}."
                ),
            ]
        )

        if reasoning.requires_attention:
            parts.append(
                "El plan requiere atención prioritaria."
            )

        if reasoning.warnings:
            parts.append(
                "Advertencias:"
            )

            for warning in reasoning.warnings:
                parts.append(
                    f"- {warning}"
                )

        return "\n".join(
            parts
        )

    def _format_conclusion(
        self,
        conclusion: AICoachConclusion,
        *,
        index: int | None = None,
    ) -> str:
        prefix = (
            f"{index}. "
            if index is not None
            else ""
        )

        priority_name = (
            self.PRIORITY_NAMES.get(
                conclusion.priority,
                conclusion.priority,
            )
        )

        parts = [
            (
                f"{prefix}{conclusion.title}."
            ),
            (
                f"Recomendación: "
                f"{conclusion.recommendation}"
            ),
            (
                f"Prioridad: {priority_name} "
                f"({self._format_number(
                    conclusion.priority_score
                )}/100)."
            ),
            (
                "Confianza: "
                f"{self._format_percentage(
                    conclusion.confidence
                )}."
            ),
        ]

        if conclusion.expected_impact != 0:
            parts.append(
                "Impacto esperado: "
                f"{self._format_signed_number(
                    conclusion.expected_impact
                )}."
            )

        if conclusion.explanation:
            parts.append(
                f"Motivo: {conclusion.explanation}"
            )

        if conclusion.evidence:
            parts.append(
                "Evidencias:"
            )

            for evidence in conclusion.evidence[:3]:
                evidence_text = (
                    f"- {evidence.description}"
                )

                if evidence.value is not None:
                    evidence_text += (
                        f": {self._format_value(
                            evidence.value
                        )}"
                    )

                parts.append(
                    evidence_text
                )

        for warning in conclusion.warnings:
            parts.append(
                f"Advertencia: {warning}"
            )

        return "\n".join(
            parts
        )

    @staticmethod
    def _find_player_conclusions(
        *,
        reasoning: AICoachReasoningResult,
        player_id: int,
    ) -> list[AICoachConclusion]:
        if player_id <= 0:
            return []

        return [
            conclusion
            for conclusion in reasoning.conclusions
            if player_id in conclusion.player_ids
        ]

    @staticmethod
    def _build_help_response() -> str:
        return "\n".join(
            [
                "Puedes preguntarme, por ejemplo:",
                "- ¿Qué debería hacer hoy?",
                "- ¿Cuál es mi once recomendado?",
                "- ¿Quién debe ser capitán?",
                "- ¿Quién es el goleador recomendado?",
                "- ¿Cuál es el mejor fichaje?",
                "- ¿A quién vendo?",
                "- ¿Cuánto saldo tengo?",
                "- ¿Qué riesgos tiene mi plantilla?",
                (
                    "- ¿Cuál es el mejor fichaje "
                    "y cuánto saldo me quedaría?"
                ),
                (
                    "- ¿Qué cambio harías para "
                    "mejorar mi once?"
                ),
            ]
        )

    @staticmethod
    def _mapping(
        value: Any,
    ) -> dict[str, Any]:
        if isinstance(
            value,
            dict,
        ):
            return value

        return {}

    @staticmethod
    def _safe_integer(
        value: Any,
        *,
        default: int,
    ) -> int:
        try:
            return int(
                value
            )

        except (
            TypeError,
            ValueError,
        ):
            return default

    @staticmethod
    def _format_percentage(
        value: Any,
    ) -> str:
        try:
            parsed = float(
                value
            )

        except (
            TypeError,
            ValueError,
        ):
            parsed = 0.0

        return (
            f"{round(parsed * 100)} %"
        )

    @staticmethod
    def _format_signed_number(
        value: float,
    ) -> str:
        prefix = (
            "+"
            if value > 0
            else ""
        )

        return (
            f"{prefix}{value:.2f}"
            .replace(".", ",")
        )

    @staticmethod
    def _format_number(
        value: float,
    ) -> str:
        return (
            f"{value:.2f}"
            .rstrip("0")
            .rstrip(".")
            .replace(".", ",")
        )

    @staticmethod
    def _format_value(
        value: Any,
    ) -> str:
        if isinstance(
            value,
            bool,
        ):
            return (
                "sí"
                if value
                else "no"
            )

        if isinstance(
            value,
            float,
        ):
            if 0.0 <= value <= 1.0:
                return (
                    f"{round(value * 100)} %"
                )

            return (
                f"{value:.2f}"
                .replace(".", ",")
            )

        if isinstance(
            value,
            int,
        ):
            if abs(value) >= 1000:
                return (
                    f"{value:,}"
                    .replace(",", ".")
                )

            return str(
                value
            )

        return str(
            value
        )