from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session


@dataclass
class AICoachToolResult:
    tool_name: str
    success: bool

    summary: str
    data: dict[str, Any] = field(
        default_factory=dict,
    )

    related_player_ids: list[int] = field(
        default_factory=list,
    )

    warnings: list[str] = field(
        default_factory=list,
    )


class AICoachTool(ABC):
    name: str
    description: str

    @abstractmethod
    def execute(
        self,
        db: Session,
        *,
        league_member_id: int,
        arguments: dict[str, Any] | None = None,
    ) -> AICoachToolResult:
        """
        Ejecuta la herramienta y devuelve un resultado
        normalizado para el AI Coach.
        """
        raise NotImplementedError