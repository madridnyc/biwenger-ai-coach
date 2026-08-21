from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PlannedToolCall:
    tool_name: str
    arguments: dict[str, Any] = field(
        default_factory=dict,
    )


class AICoachToolPlanner:
    def plan(
        self,
        *,
        message: str,
        intent: str,
    ) -> list[PlannedToolCall]:
        normalized_message = self._normalize_text(
            message
        )

        planned_calls: list[PlannedToolCall] = []

        if intent in {
            "daily_plan",
            "lineup",
            "captain",
            "goalscorer",
            "risks",
        }:
            planned_calls.append(
                PlannedToolCall(
                    tool_name="planning",
                    arguments={
                        "transfer_limit": 5,
                        "maximum_actions": 10,
                        "exclude_injured": True,
                    },
                )
            )

        elif intent in {
            "transfers",
            "sell",
        }:
            planned_calls.append(
                PlannedToolCall(
                    tool_name="transfers",
                    arguments={
                        "limit": 10,
                        "same_position_only": True,
                    },
                )
            )

        elif intent == "balance":
            planned_calls.append(
                PlannedToolCall(
                    tool_name="finance",
                )
            )

        elif intent == "help":
            return []

        else:
            planned_calls.extend(
                [
                    PlannedToolCall(
                        tool_name="planning",
                        arguments={
                            "transfer_limit": 5,
                            "maximum_actions": 5,
                            "exclude_injured": True,
                        },
                    ),
                    PlannedToolCall(
                        tool_name="transfers",
                        arguments={
                            "limit": 5,
                            "same_position_only": True,
                        },
                    ),
                    PlannedToolCall(
                        tool_name="finance",
                    ),
                ]
            )

        if self._mentions_finance(
            normalized_message
        ):
            planned_calls.append(
                PlannedToolCall(
                    tool_name="finance",
                )
            )

        if self._mentions_transfers(
            normalized_message
        ):
            planned_calls.append(
                PlannedToolCall(
                    tool_name="transfers",
                    arguments={
                        "limit": 10,
                        "same_position_only": True,
                    },
                )
            )

        if self._mentions_planning(
            normalized_message
        ):
            planned_calls.append(
                PlannedToolCall(
                    tool_name="planning",
                    arguments={
                        "transfer_limit": 5,
                        "maximum_actions": 10,
                        "exclude_injured": True,
                    },
                )
            )

        return self._remove_duplicates(
            planned_calls
        )

    @staticmethod
    def _mentions_finance(
        message: str,
    ) -> bool:
        terms = {
            "saldo",
            "dinero",
            "presupuesto",
            "millones",
            "euros",
            "precio",
            "cuanto tengo",
            "me alcanza",
            "puedo pagar",
        }

        return any(
            term in message
            for term in terms
        )

    @staticmethod
    def _mentions_transfers(
        message: str,
    ) -> bool:
        terms = {
            "fichar",
            "fichaje",
            "comprar",
            "vender",
            "vendo",
            "mercado",
            "sustituir",
            "cambiar",
            "traspaso",
        }

        return any(
            term in message
            for term in terms
        )

    @staticmethod
    def _mentions_planning(
        message: str,
    ) -> bool:
        terms = {
            "once",
            "alineacion",
            "formacion",
            "capitan",
            "goleador",
            "jornada",
            "titular",
            "titularidad",
            "riesgo",
            "riesgos",
            "plan",
        }

        return any(
            term in message
            for term in terms
        )

    @staticmethod
    def _remove_duplicates(
        calls: list[PlannedToolCall],
    ) -> list[PlannedToolCall]:
        unique_calls: list[
            PlannedToolCall
        ] = []

        seen_tool_names: set[str] = set()

        for call in calls:
            if call.tool_name in seen_tool_names:
                continue

            seen_tool_names.add(
                call.tool_name
            )

            unique_calls.append(
                call
            )

        return unique_calls

    @staticmethod
    def _normalize_text(
        value: str,
    ) -> str:
        normalized = unicodedata.normalize(
            "NFKD",
            value,
        )

        normalized = "".join(
            character
            for character in normalized
            if not unicodedata.combining(
                character
            )
        )

        normalized = normalized.lower()

        normalized = re.sub(
            r"[^a-z0-9\s]",
            " ",
            normalized,
        )

        return " ".join(
            normalized.split()
        )