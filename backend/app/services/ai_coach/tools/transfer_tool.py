from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.services.ai_coach.tools.base import (
    AICoachTool,
    AICoachToolResult,
)
from app.services.decision import TransferOptimizer


class TransferTool(AICoachTool):
    name = "transfers"

    description = (
        "Analiza compras y ventas, simula operaciones "
        "y devuelve los mejores cambios viables."
    )

    def __init__(self) -> None:
        self.optimizer = TransferOptimizer()

    def execute(
        self,
        db: Session,
        *,
        league_member_id: int,
        arguments: dict[str, Any] | None = None,
    ) -> AICoachToolResult:
        options = arguments or {}

        limit = self._safe_integer(
            options.get("limit"),
            default=10,
            minimum=1,
            maximum=100,
        )

        same_position_only = bool(
            options.get(
                "same_position_only",
                True,
            )
        )

        result = self.optimizer.optimize(
            db=db,
            league_member_id=league_member_id,
            limit=limit,
            same_position_only=(
                same_position_only
            ),
        )

        if result is None:
            return AICoachToolResult(
                tool_name=self.name,
                success=False,
                summary=(
                    "No se pudieron analizar "
                    "las operaciones de mercado."
                ),
                warnings=[
                    "No se encontró el miembro de liga.",
                ],
            )

        recommendations: list[
            dict[str, Any]
        ] = []

        related_player_ids: list[int] = []

        for recommendation in (
            result.recommendations
        ):
            sold_player = (
                recommendation.sold_player
            )

            purchased_player = (
                recommendation.purchased_player
            )

            related_player_ids.extend(
                [
                    sold_player.player_id,
                    purchased_player.player_id,
                ]
            )

            recommendations.append(
                {
                    "sold_player": {
                        "player_id": (
                            sold_player.player_id
                        ),
                        "player_name": (
                            sold_player.player_name
                        ),
                        "position": (
                            sold_player.position
                        ),
                        "price": sold_player.price,
                        "score": sold_player.score,
                        "grade": sold_player.grade,
                    },
                    "purchased_player": {
                        "player_id": (
                            purchased_player.player_id
                        ),
                        "player_name": (
                            purchased_player.player_name
                        ),
                        "position": (
                            purchased_player.position
                        ),
                        "price": (
                            purchased_player.price
                        ),
                        "score": (
                            purchased_player.score
                        ),
                        "grade": (
                            purchased_player.grade
                        ),
                    },
                    "sale_price": (
                        recommendation.sale_price
                    ),
                    "purchase_price": (
                        recommendation.purchase_price
                    ),
                    "balance_after_transfer": (
                        recommendation
                        .balance_after_transfer
                    ),
                    "score_change": (
                        recommendation.score_change
                    ),
                    "financially_viable": (
                        recommendation
                        .financially_viable
                    ),
                    "same_position": (
                        recommendation.same_position
                    ),
                    "decision": (
                        recommendation.decision
                    ),
                    "reasons": list(
                        recommendation.reasons
                    ),
                }
            )

        summary = (
            f"Se evaluaron "
            f"{result.combinations_evaluated} "
            "combinaciones y se encontraron "
            f"{result.viable_combinations} "
            "operaciones viables."
        )

        return AICoachToolResult(
            tool_name=self.name,
            success=True,
            summary=summary,
            data={
                "combinations_evaluated": (
                    result.combinations_evaluated
                ),
                "viable_combinations": (
                    result.viable_combinations
                ),
                "same_position_only": (
                    result.same_position_only
                ),
                "recommendations": (
                    recommendations
                ),
            },
            related_player_ids=list(
                dict.fromkeys(
                    related_player_ids
                )
            ),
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