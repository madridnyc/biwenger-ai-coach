from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.schemas.ai_coach_reasoning import (
    AICoachConclusion,
    AICoachEvidence,
    AICoachReasoningResult,
)
from app.services.ai_coach.tools import (
    AICoachToolResult,
)


class AICoachReasoningEngine:
    """
    Convierte resultados técnicos de las herramientas
    en conclusiones estratégicas normalizadas.

    Esta primera versión utiliza reglas deterministas.
    Más adelante podrá combinarse con modelos predictivos
    o un modelo de lenguaje.
    """

    def reason(
        self,
        *,
        intent: str,
        tool_results: list[AICoachToolResult],
    ) -> AICoachReasoningResult:
        successful_results = [
            result
            for result in tool_results
            if result.success
        ]

        failed_results = [
            result
            for result in tool_results
            if not result.success
        ]

        results_by_name = {
            result.tool_name: result
            for result in successful_results
        }

        conclusions: list[AICoachConclusion] = []

        planning_result = results_by_name.get(
            "planning"
        )

        transfer_result = results_by_name.get(
            "transfers"
        )

        finance_result = results_by_name.get(
            "finance"
        )

        if planning_result is not None:
            conclusions.extend(
                self._reason_about_planning(
                    planning_result
                )
            )

        if transfer_result is not None:
            conclusions.extend(
                self._reason_about_transfers(
                    transfer_result=transfer_result,
                    finance_result=finance_result,
                )
            )

        if finance_result is not None:
            conclusions.extend(
                self._reason_about_finances(
                    finance_result=finance_result,
                    transfer_result=transfer_result,
                )
            )

        conclusions = self._remove_duplicate_conclusions(
            conclusions
        )

        conclusions.sort(
            key=lambda conclusion: (
                -conclusion.priority_score,
                -conclusion.confidence,
                -conclusion.expected_impact,
                conclusion.title.lower(),
            )
        )

        warnings = self._collect_warnings(
            tool_results
        )

        for failed_result in failed_results:
            warnings.append(
                failed_result.summary
            )

        warnings = list(
            dict.fromkeys(
                warnings
            )
        )

        related_player_ids = (
            self._collect_related_player_ids(
                conclusions=conclusions,
                tool_results=tool_results,
            )
        )

        overall_confidence = (
            self._calculate_overall_confidence(
                conclusions
            )
        )

        requires_attention = any(
            conclusion.priority in {
                "high",
                "critical",
            }
            for conclusion in conclusions
        )

        summary = self._build_summary(
            intent=intent,
            conclusions=conclusions,
            requires_attention=requires_attention,
        )

        return AICoachReasoningResult(
            summary=summary,
            conclusions=conclusions,
            tools_used=[
                result.tool_name
                for result in successful_results
            ],
            overall_confidence=overall_confidence,
            requires_attention=requires_attention,
            related_player_ids=related_player_ids,
            warnings=warnings,
        )

    def _reason_about_planning(
        self,
        result: AICoachToolResult,
    ) -> list[AICoachConclusion]:
        data = result.data

        conclusions: list[
            AICoachConclusion
        ] = []

        formation = self._string_value(
            data.get("formation"),
            default="sin definir",
        )

        expected_points = self._safe_float(
            data.get("expected_points"),
            default=0.0,
        )

        confidence = self._clamp_probability(
            data.get("confidence")
        )

        complete_lineup = bool(
            data.get(
                "complete_lineup",
                False,
            )
        )

        if complete_lineup and confidence >= 0.70:
            priority_score = self._clamp_score(
                45.0
                + confidence * 30.0
                + min(
                    15.0,
                    expected_points / 4.0,
                )
            )

            conclusions.append(
                AICoachConclusion(
                    conclusion_type="maintain_plan",
                    title=(
                        "Mantener el plan recomendado"
                    ),
                    recommendation=(
                        "Mantén la formación "
                        f"{formation} y el once propuesto "
                        "salvo que aparezca una novedad "
                        "de última hora."
                    ),
                    explanation=(
                        "El plan está completo y presenta "
                        "una confianza suficiente para ser "
                        "la opción principal."
                    ),
                    priority="medium",
                    priority_score=priority_score,
                    confidence=confidence,
                    expected_impact=expected_points,
                    evidence=[
                        AICoachEvidence(
                            source="planning",
                            description=(
                                "Formación recomendada"
                            ),
                            value=formation,
                            weight=0.30,
                        ),
                        AICoachEvidence(
                            source="planning",
                            description=(
                                "Puntos esperados"
                            ),
                            value=expected_points,
                            weight=0.35,
                        ),
                        AICoachEvidence(
                            source="planning",
                            description=(
                                "Confianza general"
                            ),
                            value=confidence,
                            weight=0.35,
                        ),
                    ],
                )
            )

        elif not complete_lineup:
            conclusions.append(
                AICoachConclusion(
                    conclusion_type="change_lineup",
                    title=(
                        "Completar o revisar la alineación"
                    ),
                    recommendation=(
                        "Revisa la plantilla antes de cerrar "
                        "la jornada porque el once recomendado "
                        "no está completo."
                    ),
                    explanation=(
                        "Una alineación incompleta puede provocar "
                        "una pérdida importante de puntos."
                    ),
                    priority="critical",
                    priority_score=95.0,
                    confidence=max(
                        0.75,
                        confidence,
                    ),
                    expected_impact=-10.0,
                    evidence=[
                        AICoachEvidence(
                            source="planning",
                            description=(
                                "Estado de la alineación"
                            ),
                            value="incompleta",
                            weight=1.0,
                        )
                    ],
                    warnings=[
                        "El once recomendado está incompleto."
                    ],
                )
            )

        actions = data.get(
            "actions",
            [],
        )

        if isinstance(
            actions,
            list,
        ):
            for action in actions[:10]:
                if not isinstance(
                    action,
                    Mapping,
                ):
                    continue

                conclusion = (
                    self._build_action_conclusion(
                        action
                    )
                )

                if conclusion is not None:
                    conclusions.append(
                        conclusion
                    )

        return conclusions

    def _build_action_conclusion(
        self,
        action: Mapping[str, Any],
    ) -> AICoachConclusion | None:
        action_type = self._string_value(
            action.get("action_type"),
            default="",
        )

        urgency = self._string_value(
            action.get("urgency"),
            default="low",
        )

        player_id = self._safe_integer(
            action.get("player_id"),
            default=None,
        )

        player_name = self._string_value(
            action.get("player_name"),
            default="el jugador",
        )

        priority_score = self._clamp_score(
            action.get("priority_score")
        )

        confidence = self._clamp_probability(
            action.get("confidence")
        )

        expected_impact = self._safe_float(
            action.get("expected_impact"),
            default=0.0,
        )

        title = self._string_value(
            action.get("title"),
            default="Revisar decisión",
        )

        instruction = self._string_value(
            action.get("instruction"),
            default=(
                "Revisa manualmente esta decisión."
            ),
        )

        explanation = self._string_value(
            action.get("explanation"),
            default=instruction,
        )

        conclusion_type = (
            self._map_action_to_conclusion_type(
                action_type
            )
        )

        if conclusion_type is None:
            return None

        return AICoachConclusion(
            conclusion_type=conclusion_type,
            title=title,
            recommendation=instruction,
            explanation=explanation,
            priority=self._normalize_priority(
                urgency
            ),
            priority_score=priority_score,
            confidence=confidence,
            expected_impact=expected_impact,
            player_ids=(
                [player_id]
                if player_id is not None
                else []
            ),
            evidence=[
                AICoachEvidence(
                    source="planning_action",
                    description=(
                        f"Acción detectada para "
                        f"{player_name}"
                    ),
                    value=action_type,
                    weight=0.50,
                ),
                AICoachEvidence(
                    source="planning_action",
                    description=(
                        "Prioridad calculada"
                    ),
                    value=priority_score,
                    weight=0.30,
                ),
                AICoachEvidence(
                    source="planning_action",
                    description=(
                        "Impacto esperado"
                    ),
                    value=expected_impact,
                    weight=0.20,
                ),
            ],
        )

    def _reason_about_transfers(
        self,
        *,
        transfer_result: AICoachToolResult,
        finance_result: AICoachToolResult | None,
    ) -> list[AICoachConclusion]:
        recommendations = (
            transfer_result.data.get(
                "recommendations",
                [],
            )
        )

        if not isinstance(
            recommendations,
            list,
        ) or not recommendations:
            return [
                AICoachConclusion(
                    conclusion_type="avoid_transfer",
                    title=(
                        "No realizar cambios de mercado"
                    ),
                    recommendation=(
                        "Mantén la plantilla actual hasta que "
                        "aparezca una operación con mejora positiva."
                    ),
                    explanation=(
                        "El optimizador no ha encontrado una "
                        "operación viable que mejore el equipo."
                    ),
                    priority="low",
                    priority_score=30.0,
                    confidence=0.75,
                    evidence=[
                        AICoachEvidence(
                            source="transfers",
                            description=(
                                "Operaciones viables"
                            ),
                            value=0,
                            weight=1.0,
                        )
                    ],
                )
            ]

        conclusions: list[
            AICoachConclusion
        ] = []

        current_balance = 0

        if finance_result is not None:
            current_balance = self._safe_integer(
                finance_result.data.get(
                    "balance"
                ),
                default=0,
            ) or 0

        for recommendation in recommendations[:5]:
            if not isinstance(
                recommendation,
                Mapping,
            ):
                continue

            sold_player = self._mapping(
                recommendation.get(
                    "sold_player"
                )
            )

            purchased_player = self._mapping(
                recommendation.get(
                    "purchased_player"
                )
            )

            sold_player_id = self._safe_integer(
                sold_player.get(
                    "player_id"
                ),
                default=None,
            )

            purchased_player_id = self._safe_integer(
                purchased_player.get(
                    "player_id"
                ),
                default=None,
            )

            sold_player_name = self._string_value(
                sold_player.get(
                    "player_name"
                ),
                default="jugador actual",
            )

            purchased_player_name = (
                self._string_value(
                    purchased_player.get(
                        "player_name"
                    ),
                    default="jugador del mercado",
                )
            )

            score_change = self._safe_float(
                recommendation.get(
                    "score_change"
                ),
                default=0.0,
            )

            balance_after = self._safe_integer(
                recommendation.get(
                    "balance_after_transfer"
                ),
                default=current_balance,
            ) or 0

            financially_viable = bool(
                recommendation.get(
                    "financially_viable",
                    False,
                )
            )

            same_position = bool(
                recommendation.get(
                    "same_position",
                    False,
                )
            )

            if (
                not financially_viable
                or balance_after < 0
                or score_change <= 0
            ):
                continue

            confidence = self._calculate_transfer_confidence(
                score_change=score_change,
                same_position=same_position,
                balance_after=balance_after,
            )

            priority_score = self._calculate_transfer_priority(
                score_change=score_change,
                balance_after=balance_after,
                same_position=same_position,
            )

            priority = self._priority_from_score(
                priority_score
            )

            player_ids = [
                player_id
                for player_id in (
                    sold_player_id,
                    purchased_player_id,
                )
                if player_id is not None
            ]

            reasons = recommendation.get(
                "reasons",
                [],
            )

            warnings: list[str] = []

            if balance_after < 1_000_000:
                warnings.append(
                    "La operación dejaría un margen "
                    "económico muy reducido."
                )

            conclusions.append(
                AICoachConclusion(
                    conclusion_type=(
                        "execute_transfer"
                    ),
                    title=(
                        f"Fichar a "
                        f"{purchased_player_name}"
                    ),
                    recommendation=(
                        f"Vende a {sold_player_name} "
                        f"y ficha a {purchased_player_name}."
                    ),
                    explanation=(
                        "La operación mejora la media estimada "
                        f"en {score_change:.2f} puntos y deja "
                        f"un saldo de {balance_after:,} €."
                    ),
                    priority=priority,
                    priority_score=priority_score,
                    confidence=confidence,
                    expected_impact=score_change,
                    player_ids=player_ids,
                    evidence=[
                        AICoachEvidence(
                            source="transfers",
                            description=(
                                "Mejora estimada del score"
                            ),
                            value=score_change,
                            weight=0.45,
                        ),
                        AICoachEvidence(
                            source="finance",
                            description=(
                                "Saldo tras la operación"
                            ),
                            value=balance_after,
                            weight=0.30,
                        ),
                        AICoachEvidence(
                            source="transfers",
                            description=(
                                "Mantiene la posición"
                            ),
                            value=same_position,
                            weight=0.25,
                        ),
                    ],
                    warnings=warnings,
                )
            )

            if (
                isinstance(
                    reasons,
                    list,
                )
                and reasons
            ):
                conclusions[-1].evidence.extend(
                    AICoachEvidence(
                        source="transfer_reason",
                        description=str(reason),
                        weight=0.15,
                    )
                    for reason in reasons[:3]
                )

        return conclusions

    def _reason_about_finances(
        self,
        *,
        finance_result: AICoachToolResult,
        transfer_result: AICoachToolResult | None,
    ) -> list[AICoachConclusion]:
        balance = self._safe_integer(
            finance_result.data.get(
                "balance"
            ),
            default=0,
        ) or 0

        if balance < 0:
            return [
                AICoachConclusion(
                    conclusion_type="preserve_balance",
                    title="Corregir el saldo negativo",
                    recommendation=(
                        "Prioriza una venta antes de realizar "
                        "nuevas compras."
                    ),
                    explanation=(
                        "Con saldo negativo existe riesgo de "
                        "no puntuar o de incumplir las reglas "
                        "económicas de la competición."
                    ),
                    priority="critical",
                    priority_score=100.0,
                    confidence=0.99,
                    expected_impact=abs(
                        float(balance)
                    ),
                    evidence=[
                        AICoachEvidence(
                            source="finance",
                            description="Saldo actual",
                            value=balance,
                            weight=1.0,
                        )
                    ],
                    warnings=[
                        "El saldo actual es negativo."
                    ],
                )
            ]

        if balance < 1_000_000:
            return [
                AICoachConclusion(
                    conclusion_type="preserve_balance",
                    title="Conservar margen económico",
                    recommendation=(
                        "Evita operaciones de alto coste hasta "
                        "aumentar el saldo disponible."
                    ),
                    explanation=(
                        "El margen actual es reducido y limita "
                        "la capacidad de reaccionar ante nuevas "
                        "oportunidades del mercado."
                    ),
                    priority="high",
                    priority_score=78.0,
                    confidence=0.90,
                    expected_impact=0.0,
                    evidence=[
                        AICoachEvidence(
                            source="finance",
                            description="Saldo disponible",
                            value=balance,
                            weight=1.0,
                        )
                    ],
                )
            ]

        if transfer_result is None:
            return [
                AICoachConclusion(
                    conclusion_type="general_advice",
                    title="Saldo disponible",
                    recommendation=(
                        "Puedes estudiar oportunidades de mercado "
                        "sin necesidad de realizar una venta urgente."
                    ),
                    explanation=(
                        "La situación económica actual permite "
                        "mantener flexibilidad."
                    ),
                    priority="low",
                    priority_score=35.0,
                    confidence=0.85,
                    expected_impact=0.0,
                    evidence=[
                        AICoachEvidence(
                            source="finance",
                            description="Saldo disponible",
                            value=balance,
                            weight=1.0,
                        )
                    ],
                )
            ]

        return []

    @staticmethod
    def _calculate_transfer_confidence(
        *,
        score_change: float,
        same_position: bool,
        balance_after: int,
    ) -> float:
        confidence = 0.55

        confidence += min(
            0.25,
            max(
                0.0,
                score_change / 10.0,
            ),
        )

        if same_position:
            confidence += 0.10

        if balance_after >= 5_000_000:
            confidence += 0.08

        elif balance_after < 1_000_000:
            confidence -= 0.10

        return round(
            max(
                0.0,
                min(
                    0.98,
                    confidence,
                ),
            ),
            2,
        )

    @staticmethod
    def _calculate_transfer_priority(
        *,
        score_change: float,
        balance_after: int,
        same_position: bool,
    ) -> float:
        score = 45.0

        score += min(
            35.0,
            max(
                0.0,
                score_change * 12.0,
            ),
        )

        if same_position:
            score += 8.0

        if balance_after >= 5_000_000:
            score += 8.0

        elif balance_after < 1_000_000:
            score -= 15.0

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
    def _priority_from_score(
        score: float,
    ) -> str:
        if score >= 90:
            return "critical"

        if score >= 75:
            return "high"

        if score >= 50:
            return "medium"

        return "low"

    @staticmethod
    def _normalize_priority(
        value: str,
    ) -> str:
        if value in {
            "low",
            "medium",
            "high",
            "critical",
        }:
            return value

        return "medium"

    @staticmethod
    def _map_action_to_conclusion_type(
        action_type: str,
    ) -> str | None:
        normalized = action_type.lower()

        if "sell" in normalized:
            return "sell_player"

        if "protect" in normalized:
            return "protect_player"

        if "monitor" in normalized:
            return "monitor_player"

        if "avoid" in normalized:
            return "review_risk"

        if "lineup" in normalized:
            return "change_lineup"

        return None

    @staticmethod
    def _remove_duplicate_conclusions(
        conclusions: list[AICoachConclusion],
    ) -> list[AICoachConclusion]:
        unique: list[AICoachConclusion] = []

        seen: set[
            tuple[str, tuple[int, ...]]
        ] = set()

        for conclusion in conclusions:
            key = (
                conclusion.conclusion_type,
                tuple(
                    sorted(
                        conclusion.player_ids
                    )
                ),
            )

            if key in seen:
                continue

            seen.add(key)
            unique.append(conclusion)

        return unique

    @staticmethod
    def _collect_related_player_ids(
        *,
        conclusions: list[AICoachConclusion],
        tool_results: list[AICoachToolResult],
    ) -> list[int]:
        player_ids: list[int] = []

        for conclusion in conclusions:
            player_ids.extend(
                conclusion.player_ids
            )

        for result in tool_results:
            player_ids.extend(
                result.related_player_ids
            )

        return list(
            dict.fromkeys(
                player_ids
            )
        )

    @staticmethod
    def _collect_warnings(
        results: list[AICoachToolResult],
    ) -> list[str]:
        warnings: list[str] = []

        for result in results:
            warnings.extend(
                result.warnings
            )

        return list(
            dict.fromkeys(
                warnings
            )
        )

    @staticmethod
    def _calculate_overall_confidence(
        conclusions: list[AICoachConclusion],
    ) -> float:
        if not conclusions:
            return 0.0

        total_weight = sum(
            max(
                1.0,
                conclusion.priority_score,
            )
            for conclusion in conclusions
        )

        weighted_confidence = sum(
            conclusion.confidence
            * max(
                1.0,
                conclusion.priority_score,
            )
            for conclusion in conclusions
        )

        if total_weight <= 0:
            return 0.0

        return round(
            weighted_confidence
            / total_weight,
            2,
        )

    @staticmethod
    def _build_summary(
        *,
        intent: str,
        conclusions: list[AICoachConclusion],
        requires_attention: bool,
    ) -> str:
        if not conclusions:
            return (
                "No existen conclusiones suficientes "
                "para construir una recomendación."
            )

        top_conclusion = conclusions[0]

        attention_text = (
            " El plan requiere atención."
            if requires_attention
            else ""
        )

        return (
            f"Se han generado "
            f"{len(conclusions)} conclusión(es) "
            f"para la intención {intent}. "
            f"La principal recomendación es: "
            f"{top_conclusion.recommendation}"
            f"{attention_text}"
        )

    @staticmethod
    def _priority_from_value(
        value: Any,
    ) -> str:
        return (
            AICoachReasoningEngine
            ._priority_from_score(
                AICoachReasoningEngine
                ._clamp_score(value)
            )
        )

    @staticmethod
    def _clamp_score(
        value: Any,
    ) -> float:
        parsed = (
            AICoachReasoningEngine
            ._safe_float(
                value,
                default=0.0,
            )
        )

        return round(
            max(
                0.0,
                min(
                    100.0,
                    parsed,
                ),
            ),
            2,
        )

    @staticmethod
    def _clamp_probability(
        value: Any,
    ) -> float:
        parsed = (
            AICoachReasoningEngine
            ._safe_float(
                value,
                default=0.0,
            )
        )

        return round(
            max(
                0.0,
                min(
                    1.0,
                    parsed,
                ),
            ),
            2,
        )

    @staticmethod
    def _mapping(
        value: Any,
    ) -> dict[str, Any]:
        if isinstance(
            value,
            Mapping,
        ):
            return dict(value)

        return {}

    @staticmethod
    def _safe_integer(
        value: Any,
        *,
        default: int | None,
    ) -> int | None:
        if value is None:
            return default

        try:
            return int(value)

        except (
            TypeError,
            ValueError,
        ):
            return default

    @staticmethod
    def _safe_float(
        value: Any,
        *,
        default: float,
    ) -> float:
        if value is None:
            return default

        try:
            return float(value)

        except (
            TypeError,
            ValueError,
        ):
            return default

    @staticmethod
    def _string_value(
        value: Any,
        *,
        default: str,
    ) -> str:
        if value is None:
            return default

        text = str(value).strip()

        return text or default