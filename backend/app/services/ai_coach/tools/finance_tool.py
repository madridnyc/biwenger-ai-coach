from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.league_member import LeagueMember
from app.services.ai_coach.tools.base import (
    AICoachTool,
    AICoachToolResult,
)


class FinanceTool(AICoachTool):
    name = "finance"

    description = (
        "Consulta el saldo y la situación económica "
        "del miembro de liga."
    )

    def execute(
        self,
        db: Session,
        *,
        league_member_id: int,
        arguments: dict[str, Any] | None = None,
    ) -> AICoachToolResult:
        del arguments

        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return AICoachToolResult(
                tool_name=self.name,
                success=False,
                summary=(
                    "No se pudo consultar el saldo."
                ),
                warnings=[
                    "No se encontró el miembro de liga.",
                ],
            )

        formatted_balance = (
            f"{league_member.balance:,}"
            .replace(",", ".")
        )

        return AICoachToolResult(
            tool_name=self.name,
            success=True,
            summary=(
                "El saldo disponible es de "
                f"{formatted_balance} €."
            ),
            data={
                "league_member_id": (
                    league_member.id
                ),
                "balance": league_member.balance,
                "team_name": (
                    league_member.team_name
                ),
            },
        )