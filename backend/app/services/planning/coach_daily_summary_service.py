from __future__ import annotations

from app.schemas.coach_action import CoachAction
from app.schemas.coach_daily_summary import (
    CoachDailyPlayerSummary,
    CoachDailySummaryResponse,
)
from app.schemas.coach_orchestration import (
    CoachOrchestrationResponse,
)
from app.schemas.squad_strategy_summary import (
    SquadStrategyPlayer,
)


class CoachDailySummaryService:
    MAX_PROTECT_ACTIONS = 2
    MAX_KEEP_ACTIONS = 1
    MAX_MONITOR_ACTIONS = 1

    def build(
        self,
        *,
        orchestration: CoachOrchestrationResponse,
    ) -> CoachDailySummaryResponse:
        plan = orchestration.plan
        strategy_summary = plan.strategy_summary

        if strategy_summary is None:
            headline = (
                "No existe todavía un resumen estratégico."
            )

            protected_players: list[
                SquadStrategyPlayer
            ] = []

            players_to_keep: list[
                SquadStrategyPlayer
            ] = []

            players_to_monitor: list[
                SquadStrategyPlayer
            ] = []

            players_to_sell: list[
                SquadStrategyPlayer
            ] = []

            urgent_sales: list[
                SquadStrategyPlayer
            ] = []

            high_risk_players: list[
                SquadStrategyPlayer
            ] = []

        else:
            headline = strategy_summary.headline

            protected_players = (
                strategy_summary.protected_players
            )

            players_to_keep = (
                strategy_summary.players_to_keep
            )

            players_to_monitor = (
                strategy_summary.players_to_monitor
            )

            players_to_sell = (
                strategy_summary.players_to_sell
            )

            urgent_sales = (
                strategy_summary.urgent_sales
            )

            high_risk_players = (
                strategy_summary.high_risk_players
            )

        return CoachDailySummaryResponse(
            league_member_id=(
                orchestration.league_member_id
            ),
            generated_at=orchestration.generated_at,
            formation=plan.formation,
            complete_lineup=plan.complete_lineup,
            captain=(
                plan.captain.player_name
                if plan.captain is not None
                else None
            ),
            goalscorer=(
                plan.goalscorer.player_name
                if plan.goalscorer is not None
                else None
            ),
            expected_points=plan.expected_points,
            lineup_score=plan.lineup_score,
            lineup_average_score=(
                plan.lineup_average_score
            ),
            confidence=plan.confidence,
            strategic_confidence=(
                plan.strategic_confidence
            ),
            requires_attention=(
                orchestration.requires_attention
            ),
            headline=headline,
            summary=self._build_summary(
                orchestration=orchestration,
            ),
            players_to_protect=(
                self._build_players(
                    protected_players
                )
            ),
            players_to_keep=(
                self._build_players(
                    players_to_keep
                )
            ),
            players_to_monitor=(
                self._build_players(
                    players_to_monitor
                )
            ),
            players_to_sell=(
                self._build_players(
                    players_to_sell
                )
            ),
            urgent_sales=(
                self._build_players(
                    urgent_sales
                )
            ),
            high_risk_players=(
                self._build_players(
                    high_risk_players
                )
            ),
            recommended_transfers=(
                self._build_transfer_descriptions(
                    orchestration
                )
            ),
            warnings=self._build_warnings(
                orchestration
            ),
            top_actions=self._build_top_actions(
                orchestration
            ),
        )

    @classmethod
    def _build_players(
        cls,
        players: list[SquadStrategyPlayer],
    ) -> list[CoachDailyPlayerSummary]:
        return [
            cls._build_player(player)
            for player in players
        ]

    @staticmethod
    def _build_player(
        player: SquadStrategyPlayer,
    ) -> CoachDailyPlayerSummary:
        return CoachDailyPlayerSummary(
            player_id=player.player_id,
            player_name=player.player_name,
            decision=player.decision,
            score=player.score,
            priority=player.priority,
            confidence=player.confidence,
            risk_score=player.risk_score,
            potential_score=player.potential_score,
        )

    @staticmethod
    def _build_transfer_descriptions(
        orchestration: CoachOrchestrationResponse,
    ) -> list[str]:
        descriptions: list[str] = []

        for transfer in (
            orchestration.plan.recommended_transfers
        ):
            descriptions.append(
                (
                    f"Vender a "
                    f"{transfer.sold_player.player_name} "
                    f"y comprar a "
                    f"{transfer.purchased_player.player_name}. "
                    f"Mejora estimada: "
                    f"{transfer.score_change:.2f} puntos."
                )
            )

        return descriptions

    @staticmethod
    def _build_warnings(
        orchestration: CoachOrchestrationResponse,
    ) -> list[str]:
        warnings = list(
            orchestration.plan.warnings
        )

        strategy_summary = (
            orchestration.plan.strategy_summary
        )

        if strategy_summary is not None:
            warnings.extend(
                strategy_summary.weaknesses
            )

        return list(
            dict.fromkeys(warnings)
        )

    @classmethod
    def _build_top_actions(
        cls,
        orchestration: CoachOrchestrationResponse,
    ) -> list[str]:
        actions = list(
            orchestration
            .prioritized_actions
            .top_actions
        )

        selected_actions: list[CoachAction] = []

        protect_actions = [
            action
            for action in actions
            if action.action_type
            == "strategic_protect"
        ]

        keep_actions = [
            action
            for action in actions
            if action.action_type
            == "strategic_keep"
        ]

        monitor_actions = [
            action
            for action in actions
            if action.action_type
            == "strategic_monitor"
        ]

        sell_actions = [
            action
            for action in actions
            if action.action_type
            in {
                "strategic_sell",
                "strategic_sell_now",
            }
        ]

        risk_actions = [
            action
            for action in actions
            if action.action_type
            == "strategic_avoid"
        ]

        general_actions = [
            action
            for action in actions
            if not action.action_type.startswith(
                "strategic_"
            )
        ]

        selected_actions.extend(
            sell_actions
        )

        selected_actions.extend(
            risk_actions
        )

        selected_actions.extend(
            protect_actions[
                :cls.MAX_PROTECT_ACTIONS
            ]
        )

        selected_actions.extend(
            keep_actions[
                :cls.MAX_KEEP_ACTIONS
            ]
        )

        selected_actions.extend(
            monitor_actions[
                :cls.MAX_MONITOR_ACTIONS
            ]
        )

        selected_actions.extend(
            general_actions
        )

        unique_actions = (
            cls._remove_duplicate_actions(
                selected_actions
            )
        )

        unique_actions.sort(
            key=lambda action: (
                -action.priority_score,
                -action.confidence,
                action.title.lower(),
            )
        )

        return [
            cls._format_action(action)
            for action in unique_actions[:5]
        ]

    @staticmethod
    def _remove_duplicate_actions(
        actions: list[CoachAction],
    ) -> list[CoachAction]:
        unique_actions: list[CoachAction] = []

        seen_keys: set[
            tuple[str, int | None]
        ] = set()

        for action in actions:
            key = (
                action.action_type,
                action.player_id,
            )

            if key in seen_keys:
                continue

            seen_keys.add(key)
            unique_actions.append(action)

        return unique_actions

    @staticmethod
    def _format_action(
        action: CoachAction,
    ) -> str:
        title = action.title.strip()
        instruction = action.instruction.strip()

        if not title:
            return instruction

        if not instruction:
            return title

        normalized_instruction = (
            instruction[0].lower()
            + instruction[1:]
            if len(instruction) > 1
            else instruction.lower()
        )

        return (
            f"{title}: "
            f"{normalized_instruction}"
        )

    @staticmethod
    def _build_summary(
        *,
        orchestration: CoachOrchestrationResponse,
    ) -> str:
        plan = orchestration.plan
        strategy_summary = plan.strategy_summary

        parts: list[str] = []

        if strategy_summary is not None:
            parts.append(
                strategy_summary.headline
            )

            parts.append(
                strategy_summary.overview
            )

        if plan.formation is not None:
            parts.append(
                f"La formación recomendada es "
                f"{plan.formation}."
            )

        if plan.captain is not None:
            parts.append(
                f"El capitán recomendado es "
                f"{plan.captain.player_name}."
            )

        if plan.goalscorer is not None:
            parts.append(
                f"El goleador recomendado es "
                f"{plan.goalscorer.player_name}."
            )

        if orchestration.requires_attention:
            parts.append(
                "El plan contiene acciones que requieren "
                "atención."
            )

        else:
            parts.append(
                "No hay acciones urgentes en este momento."
            )

        parts.append(
            f"La confianza general del plan es "
            f"{round(plan.confidence * 100)} %."
        )

        return " ".join(parts)