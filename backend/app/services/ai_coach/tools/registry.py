from __future__ import annotations

from app.services.ai_coach.tools.base import (
    AICoachTool,
)
from app.services.ai_coach.tools.finance_tool import (
    FinanceTool,
)
from app.services.ai_coach.tools.planning_tool import (
    PlanningTool,
)
from app.services.ai_coach.tools.transfer_tool import (
    TransferTool,
)


class AICoachToolRegistry:
    def __init__(self) -> None:
        tools: list[AICoachTool] = [
            PlanningTool(),
            TransferTool(),
            FinanceTool(),
        ]

        self._tools = {
            tool.name: tool
            for tool in tools
        }

    def get(
        self,
        tool_name: str,
    ) -> AICoachTool | None:
        return self._tools.get(
            tool_name
        )

    def require(
        self,
        tool_name: str,
    ) -> AICoachTool:
        tool = self.get(
            tool_name
        )

        if tool is None:
            raise ValueError(
                "Herramienta desconocida: "
                f"{tool_name}."
            )

        return tool

    def names(
        self,
    ) -> list[str]:
        return sorted(
            self._tools
        )

    def descriptions(
        self,
    ) -> dict[str, str]:
        return {
            name: tool.description
            for name, tool in self._tools.items()
        }