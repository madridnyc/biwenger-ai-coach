from __future__ import annotations

from app.schemas.player_decision_aggregation import (
    AggregatedPlayerDecision,
)
from app.schemas.squad_strategy_summary import (
    SquadStrategyPlayer,
    SquadStrategySummaryResponse,
)


class SquadStrategySummaryService:
    def build(
        self,
        *,
        decisions: list[
            AggregatedPlayerDecision
        ],
    ) -> SquadStrategySummaryResponse:
        ordered_decisions = sorted(
            decisions,
            key=lambda item: (
                self._decision_order(
                    item.decision
                ),
                -item.priority,
                -item.confidence,
                item.player_name.lower(),
            ),
        )

        protected_players = self._build_players(
            decisions=ordered_decisions,
            accepted_decisions={"protect"},
        )

        players_to_keep = self._build_players(
            decisions=ordered_decisions,
            accepted_decisions={"keep"},
        )

        players_to_monitor = self._build_players(
            decisions=ordered_decisions,
            accepted_decisions={"monitor"},
        )

        players_to_sell = self._build_players(
            decisions=ordered_decisions,
            accepted_decisions={"sell"},
        )

        urgent_sales = self._build_players(
            decisions=ordered_decisions,
            accepted_decisions={"sell_now"},
        )

        high_risk_players = (
            self._build_players(
                decisions=ordered_decisions,
                accepted_decisions={"avoid"},
            )
        )

        players_count = len(
            ordered_decisions
        )

        average_score = self._calculate_average(
            [
                decision.score
                for decision in ordered_decisions
            ]
        )

        average_confidence = (
            self._calculate_average(
                [
                    decision.confidence
                    for decision
                    in ordered_decisions
                ]
            )
        )

        average_risk = self._calculate_average(
            [
                decision.risk_score
                for decision in ordered_decisions
            ]
        )

        average_potential = (
            self._calculate_average(
                [
                    decision.potential_score
                    for decision
                    in ordered_decisions
                ]
            )
        )

        strengths = self._build_strengths(
            protected_players=protected_players,
            players_to_keep=players_to_keep,
            average_risk=average_risk,
            average_potential=average_potential,
        )

        weaknesses = self._build_weaknesses(
            players_to_monitor=players_to_monitor,
            players_to_sell=players_to_sell,
            urgent_sales=urgent_sales,
            high_risk_players=high_risk_players,
            average_score=average_score,
            average_confidence=(
                average_confidence
            ),
        )

        return SquadStrategySummaryResponse(
            players_count=players_count,
            protect_count=len(
                protected_players
            ),
            keep_count=len(
                players_to_keep
            ),
            monitor_count=len(
                players_to_monitor
            ),
            sell_count=len(
                players_to_sell
            ),
            sell_now_count=len(
                urgent_sales
            ),
            avoid_count=len(
                high_risk_players
            ),
            average_score=average_score,
            average_confidence=(
                average_confidence
            ),
            average_risk=average_risk,
            average_potential=(
                average_potential
            ),
            headline=self._build_headline(
                players_count=players_count,
                protected_players=(
                    protected_players
                ),
                players_to_keep=(
                    players_to_keep
                ),
                players_to_monitor=(
                    players_to_monitor
                ),
                players_to_sell=(
                    players_to_sell
                ),
                urgent_sales=urgent_sales,
                high_risk_players=(
                    high_risk_players
                ),
            ),
            overview=self._build_overview(
                players_count=players_count,
                protected_players=(
                    protected_players
                ),
                players_to_keep=(
                    players_to_keep
                ),
                players_to_monitor=(
                    players_to_monitor
                ),
                players_to_sell=(
                    players_to_sell
                ),
                urgent_sales=urgent_sales,
                high_risk_players=(
                    high_risk_players
                ),
            ),
            protected_players=protected_players,
            players_to_keep=players_to_keep,
            players_to_monitor=(
                players_to_monitor
            ),
            players_to_sell=players_to_sell,
            urgent_sales=urgent_sales,
            high_risk_players=(
                high_risk_players
            ),
            strengths=strengths,
            weaknesses=weaknesses,
        )

    @classmethod
    def _build_players(
        cls,
        *,
        decisions: list[
            AggregatedPlayerDecision
        ],
        accepted_decisions: set[str],
    ) -> list[SquadStrategyPlayer]:
        return [
            cls._build_player(
                decision
            )
            for decision in decisions
            if decision.decision
            in accepted_decisions
        ]

    @staticmethod
    def _build_player(
        decision: AggregatedPlayerDecision,
    ) -> SquadStrategyPlayer:
        return SquadStrategyPlayer(
            player_id=decision.player_id,
            player_name=decision.player_name,
            decision=decision.decision,
            priority=decision.priority,
            score=decision.score,
            grade=decision.grade,
            confidence=decision.confidence,
            risk_score=decision.risk_score,
            potential_score=(
                decision.potential_score
            ),
            opportunity_score=(
                decision.opportunity_score
            ),
            expected_profit=(
                decision.expected_profit
            ),
            expected_roi_percentage=(
                decision
                .expected_roi_percentage
            ),
            summary=decision.summary,
            warnings=decision.warnings,
        )

    @staticmethod
    def _calculate_average(
        values: list[int | float],
    ) -> float:
        if not values:
            return 0.0

        return round(
            sum(values) / len(values),
            2,
        )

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
    def _build_headline(
        *,
        players_count: int,
        protected_players: list[
            SquadStrategyPlayer
        ],
        players_to_keep: list[
            SquadStrategyPlayer
        ],
        players_to_monitor: list[
            SquadStrategyPlayer
        ],
        players_to_sell: list[
            SquadStrategyPlayer
        ],
        urgent_sales: list[
            SquadStrategyPlayer
        ],
        high_risk_players: list[
            SquadStrategyPlayer
        ],
    ) -> str:
        if players_count == 0:
            return (
                "No hay jugadores disponibles "
                "para el análisis."
            )

        if urgent_sales:
            return (
                "La plantilla requiere una actuación "
                "urgente para reducir riesgos."
            )

        if high_risk_players:
            return (
                "La plantilla tiene una base válida, "
                "pero existen riesgos que deben controlarse."
            )

        stable_core_count = (
            len(protected_players)
            + len(players_to_keep)
        )

        sales_count = len(
            players_to_sell
        )

        if (
            stable_core_count >= 6
            and sales_count <= 2
        ):
            return (
                "La plantilla tiene una buena base sobre "
                "la que construir."
            )

        if protected_players:
            return (
                "La prioridad es proteger a los jugadores "
                "clave y mantener el núcleo principal."
            )

        if (
            stable_core_count >= 5
            and sales_count <= 3
        ):
            return (
                "La plantilla es estable y solo requiere "
                "ajustes puntuales."
            )

        if (
            sales_count > 0
            and sales_count
            < players_count / 3
        ):
            return (
                "Conviene estudiar algunas ventas sin "
                "desmontar el núcleo de la plantilla."
            )

        if (
            len(players_to_monitor)
            >= players_count / 2
        ):
            return (
                "La plantilla necesita más datos antes "
                "de tomar decisiones importantes."
            )

        return (
            "La plantilla requiere ajustes graduales "
            "y seguimiento."
        )

    @staticmethod
    def _build_overview(
        *,
        players_count: int,
        protected_players: list[
            SquadStrategyPlayer
        ],
        players_to_keep: list[
            SquadStrategyPlayer
        ],
        players_to_monitor: list[
            SquadStrategyPlayer
        ],
        players_to_sell: list[
            SquadStrategyPlayer
        ],
        urgent_sales: list[
            SquadStrategyPlayer
        ],
        high_risk_players: list[
            SquadStrategyPlayer
        ],
    ) -> str:
        if players_count == 0:
            return (
                "No hay jugadores disponibles para "
                "generar el resumen estratégico."
            )

        stable_core_count = (
            len(protected_players)
            + len(players_to_keep)
        )

        parts = [
            (
                f"Se han analizado "
                f"{players_count} jugadores."
            ),
            (
                f"El núcleo recomendado está formado "
                f"por {stable_core_count} jugador(es): "
                f"{len(protected_players)} para proteger "
                f"y {len(players_to_keep)} para mantener."
            ),
            (
                f"Hay {len(players_to_monitor)} jugador(es) "
                f"que necesitan seguimiento."
            ),
        ]

        if players_to_sell:
            sale_names = ", ".join(
                player.player_name
                for player
                in players_to_sell[:3]
            )

            parts.append(
                f"Se recomienda estudiar "
                f"{len(players_to_sell)} venta(s): "
                f"{sale_names}."
            )

        else:
            parts.append(
                "No hay ventas ordinarias claramente "
                "recomendadas."
            )

        if urgent_sales:
            urgent_names = ", ".join(
                player.player_name
                for player
                in urgent_sales
            )

            parts.append(
                "Las ventas prioritarias son: "
                f"{urgent_names}."
            )

        if high_risk_players:
            risk_names = ", ".join(
                player.player_name
                for player
                in high_risk_players
            )

            parts.append(
                "Los jugadores que requieren una gestión "
                f"prudente del riesgo son: {risk_names}."
            )

        return " ".join(parts)

    @staticmethod
    def _build_strengths(
        *,
        protected_players: list[
            SquadStrategyPlayer
        ],
        players_to_keep: list[
            SquadStrategyPlayer
        ],
        average_risk: float,
        average_potential: float,
    ) -> list[str]:
        strengths: list[str] = []

        stable_players_count = (
            len(protected_players)
            + len(players_to_keep)
        )

        if stable_players_count >= 5:
            strengths.append(
                "La plantilla dispone de un núcleo amplio "
                "de jugadores que conviene conservar."
            )

        if protected_players:
            protected_names = ", ".join(
                player.player_name
                for player
                in protected_players[:4]
            )

            strengths.append(
                "Los principales activos estratégicos "
                f"son: {protected_names}."
            )

        if average_risk <= 45:
            strengths.append(
                "El riesgo medio de la plantilla se "
                "mantiene en un nivel controlable."
            )

        if average_potential >= 55:
            strengths.append(
                "El potencial medio de la plantilla es "
                "positivo."
            )

        return strengths

    @staticmethod
    def _build_weaknesses(
        *,
        players_to_monitor: list[
            SquadStrategyPlayer
        ],
        players_to_sell: list[
            SquadStrategyPlayer
        ],
        urgent_sales: list[
            SquadStrategyPlayer
        ],
        high_risk_players: list[
            SquadStrategyPlayer
        ],
        average_score: float,
        average_confidence: float,
    ) -> list[str]:
        weaknesses: list[str] = []

        if urgent_sales:
            urgent_names = ", ".join(
                player.player_name
                for player
                in urgent_sales
            )

            weaknesses.append(
                "Existen ventas prioritarias: "
                f"{urgent_names}."
            )

        if players_to_sell:
            sale_names = ", ".join(
                player.player_name
                for player
                in players_to_sell[:3]
            )

            weaknesses.append(
                "Conviene valorar la salida de: "
                f"{sale_names}."
            )

        if high_risk_players:
            risk_names = ", ".join(
                player.player_name
                for player
                in high_risk_players[:3]
            )

            weaknesses.append(
                "Los jugadores con mayor riesgo son: "
                f"{risk_names}."
            )

        if len(players_to_monitor) >= 5:
            weaknesses.append(
                "Una parte importante de la plantilla "
                "todavía necesita seguimiento."
            )

        if average_score < 45:
            weaknesses.append(
                "La valoración media de la plantilla es "
                "baja."
            )

        if average_confidence < 0.50:
            weaknesses.append(
                "La confianza estratégica todavía es "
                "baja por la fase de pretemporada y el "
                "histórico limitado."
            )

        return weaknesses