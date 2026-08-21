from __future__ import annotations

from typing import Any


class AICoachResponseBuilder:
    POSITION_NAMES = {
        "goalkeeper": "portero",
        "defender": "defensa",
        "midfielder": "centrocampista",
        "forward": "delantero",
    }

    @classmethod
    def build_daily_plan(
        cls,
        orchestration: Any,
    ) -> tuple[str, list[int], list[str]]:
        plan = orchestration.plan

        actions = (
            orchestration
            .prioritized_actions
            .top_actions
        )

        parts = [
            "Este es mi plan recomendado para hoy.",
            (
                "Formación: "
                f"{plan.formation or 'sin definir'}."
            ),
            (
                "Puntos esperados: "
                f"{plan.expected_points}."
            ),
            (
                "Confianza general: "
                f"{round(plan.confidence * 100)} %."
            ),
        ]

        related_player_ids: list[int] = []

        if plan.captain is not None:
            parts.append(
                "Capitán recomendado: "
                f"{plan.captain.player_name}."
            )

            related_player_ids.append(
                plan.captain.player_id
            )

        if plan.goalscorer is not None:
            parts.append(
                "Goleador recomendado: "
                f"{plan.goalscorer.player_name}."
            )

            related_player_ids.append(
                plan.goalscorer.player_id
            )

        if actions:
            parts.append(
                "Acciones prioritarias:"
            )

            for action in actions[:5]:
                action_parts = [
                    f"{action.rank}.",
                    action.title.rstrip("."),
                ]

                if action.player_name:
                    action_parts.append(
                        f"Jugador: {action.player_name}"
                    )

                action_parts.append(
                    action.instruction.rstrip(".")
                )

                parts.append(
                    " ".join(action_parts) + "."
                )

                if action.player_id is not None:
                    related_player_ids.append(
                        action.player_id
                    )

        else:
            parts.append(
                "No hay acciones urgentes."
            )

        warnings = list(
            getattr(
                plan,
                "warnings",
                [],
            )
        )

        return (
            "\n".join(parts),
            list(
                dict.fromkeys(
                    related_player_ids
                )
            ),
            warnings,
        )

    @classmethod
    def build_lineup(
        cls,
        orchestration: Any,
    ) -> tuple[str, list[int], list[str]]:
        plan = orchestration.plan

        parts = [
            (
                "El once recomendado utiliza "
                f"una formación {plan.formation}."
            ),
            "",
        ]

        player_ids: list[int] = []

        for player in plan.starting_lineup:
            position_name = (
                cls.POSITION_NAMES.get(
                    player.position,
                    player.position,
                )
            )

            parts.append(
                f"- {player.player_name}: "
                f"{position_name}, "
                f"score {player.score}/100."
            )

            player_ids.append(
                player.player_id
            )

        parts.append("")

        parts.append(
            "Puntos esperados del once: "
            f"{plan.expected_points}."
        )

        parts.append(
            "Confianza: "
            f"{round(plan.confidence * 100)} %."
        )

        warnings = list(
            getattr(
                plan,
                "warnings",
                [],
            )
        )

        return (
            "\n".join(parts),
            player_ids,
            warnings,
        )

    @staticmethod
    def build_captain(
        orchestration: Any,
    ) -> tuple[str, list[int], list[str]]:
        captain = orchestration.plan.captain

        if captain is None:
            return (
                "No existe un capitán recomendado.",
                [],
                [
                    "El plan no ha podido seleccionar "
                    "un capitán.",
                ],
            )

        message = "\n".join(
            [
                (
                    "Mi capitán recomendado es "
                    f"{captain.player_name}."
                ),
                (
                    "Puntos previstos: "
                    f"{captain.next_fixture_points}."
                ),
                (
                    "Probabilidad de titularidad: "
                    f"{round(
                        captain.starting_probability
                        * 100
                    )} %."
                ),
                (
                    "Minutos esperados: "
                    f"{captain.expected_minutes}."
                ),
                (
                    "Confianza de la predicción: "
                    f"{round(
                        captain.prediction_confidence
                        * 100
                    )} %."
                ),
            ]
        )

        return (
            message,
            [captain.player_id],
            [],
        )

    @staticmethod
    def build_goalscorer(
        orchestration: Any,
    ) -> tuple[str, list[int], list[str]]:
        goalscorer = (
            orchestration.plan.goalscorer
        )

        if goalscorer is None:
            return (
                "No existe un goleador recomendado.",
                [],
                [
                    "El plan no ha podido seleccionar "
                    "un goleador.",
                ],
            )

        message = "\n".join(
            [
                (
                    "Mi goleador recomendado es "
                    f"{goalscorer.player_name}."
                ),
                (
                    "Puntos previstos: "
                    f"{goalscorer.next_fixture_points}."
                ),
                (
                    "Probabilidad de titularidad: "
                    f"{round(
                        goalscorer
                        .starting_probability
                        * 100
                    )} %."
                ),
                (
                    "Minutos esperados: "
                    f"{goalscorer.expected_minutes}."
                ),
                (
                    "Rival: "
                    f"{goalscorer.opponent_name
                       or 'no disponible'}."
                ),
            ]
        )

        return (
            message,
            [goalscorer.player_id],
            [],
        )

    @staticmethod
    def build_transfers(
        optimization: Any,
    ) -> tuple[str, list[int], list[str]]:
        recommendations = (
            optimization.recommendations
        )

        if not recommendations:
            return (
                "No he encontrado operaciones "
                "de fichaje que mejoren la plantilla.",
                [],
                [],
            )

        parts = [
            (
                "He analizado "
                f"{optimization.combinations_evaluated} "
                "combinaciones."
            ),
            (
                f"{optimization.viable_combinations} "
                "son viables."
            ),
            "",
            "Mis mejores operaciones son:",
        ]

        player_ids: list[int] = []

        for index, recommendation in enumerate(
            recommendations[:5],
            start=1,
        ):
            parts.append(
                (
                    f"{index}. Vender a "
                    f"{recommendation.sold_player.player_name} "
                    "y comprar a "
                    f"{recommendation.purchased_player.player_name}. "
                    "Mejora estimada: "
                    f"+{recommendation.score_change:.2f}. "
                    "Saldo restante: "
                    f"{recommendation.balance_after_transfer:,} €."
                )
            )

            player_ids.extend(
                [
                    recommendation
                    .sold_player
                    .player_id,
                    recommendation
                    .purchased_player
                    .player_id,
                ]
            )

        return (
            "\n".join(parts),
            list(
                dict.fromkeys(
                    player_ids
                )
            ),
            [],
        )

    @staticmethod
    def build_sell(
        optimization: Any,
    ) -> tuple[str, list[int], list[str]]:
        recommendations = (
            optimization.recommendations
        )

        if not recommendations:
            return (
                "No he encontrado una venta clara "
                "que mejore la plantilla.",
                [],
                [],
            )

        best_by_sold_player: dict[
            int,
            Any,
        ] = {}

        for recommendation in recommendations:
            player_id = (
                recommendation
                .sold_player
                .player_id
            )

            current = best_by_sold_player.get(
                player_id
            )

            if (
                current is None
                or recommendation.score_change
                > current.score_change
            ):
                best_by_sold_player[
                    player_id
                ] = recommendation

        ordered = sorted(
            best_by_sold_player.values(),
            key=lambda recommendation: (
                -recommendation.score_change,
                recommendation
                .sold_player
                .player_name
                .lower(),
            ),
        )

        parts = [
            "Los jugadores con mayor potencial "
            "de salida son:",
        ]

        player_ids: list[int] = []

        for index, recommendation in enumerate(
            ordered[:5],
            start=1,
        ):
            parts.append(
                (
                    f"{index}. "
                    f"{recommendation.sold_player.player_name}. "
                    "Su mejor sustituto disponible es "
                    f"{recommendation.purchased_player.player_name}, "
                    "con una mejora estimada de "
                    f"+{recommendation.score_change:.2f}."
                )
            )

            player_ids.append(
                recommendation
                .sold_player
                .player_id
            )

        return (
            "\n".join(parts),
            player_ids,
            [],
        )

    @staticmethod
    def build_balance(
        league_member: Any,
    ) -> tuple[str, list[int], list[str]]:
        formatted_balance = (
            f"{league_member.balance:,}"
            .replace(",", ".")
        )

        return (
            (
                "Tu saldo disponible es de "
                f"{formatted_balance} €."
            ),
            [],
            [],
        )

    @staticmethod
    def build_risks(
        orchestration: Any,
    ) -> tuple[str, list[int], list[str]]:
        plan = orchestration.plan

        actions = (
            orchestration
            .prioritized_actions
            .top_actions
        )

        risky_actions = [
            action
            for action in actions
            if action.urgency in {
                "high",
                "critical",
            }
        ]

        warnings = list(
            getattr(
                plan,
                "warnings",
                [],
            )
        )

        if not risky_actions and not warnings:
            return (
                "No he detectado riesgos importantes "
                "en el plan actual.",
                [],
                [],
            )

        parts = [
            "Estos son los principales riesgos:",
        ]

        player_ids: list[int] = []

        for action in risky_actions:
            action_description = (
                f"- {action.title}"
            )

            if action.player_name:
                action_description += (
                    f" ({action.player_name})"
                )

            action_description += (
                f": {action.explanation}"
            )

            parts.append(
                action_description
            )

            if action.player_id is not None:
                player_ids.append(
                    action.player_id
                )

        for warning in warnings:
            parts.append(
                f"- {warning}"
            )

        return (
            "\n".join(parts),
            list(
                dict.fromkeys(
                    player_ids
                )
            ),
            warnings,
        )

    @staticmethod
    def build_help(
    ) -> tuple[str, list[int], list[str]]:
        return (
            "\n".join(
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
                ]
            ),
            [],
            [],
        )