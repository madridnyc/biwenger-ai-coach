from app.schemas.coach_plan import CoachPlanResponse
from app.schemas.coach_plan_diff import (
    CoachPlanDiffResponse,
    PlanChange,
    PlanChangeSeverity,
)


class PlanDiffService:
    SEVERITY_ORDER = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4,
    }

    def compare(
        self,
        *,
        old_plan: CoachPlanResponse | None,
        new_plan: CoachPlanResponse,
    ) -> CoachPlanDiffResponse:
        if old_plan is None:
            changes = [
                PlanChange(
                    change_type="plan_created",
                    severity="medium",
                    title="Nuevo plan disponible",
                    message=(
                        "El entrenador ha generado el primer plan "
                        "automático para tu plantilla."
                    ),
                    old_value=None,
                    new_value="Plan generado",
                )
            ]

            return self._build_response(
                league_member_id=new_plan.league_member_id,
                changes=changes,
            )

        if (
            old_plan.league_member_id
            != new_plan.league_member_id
        ):
            raise ValueError(
                "Los planes pertenecen a miembros de liga diferentes."
            )

        changes: list[PlanChange] = []

        self._compare_formation(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        self._compare_lineup(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        self._compare_captain(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        self._compare_goalscorer(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        self._compare_transfers(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        self._compare_sales(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        self._compare_expected_points(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        self._compare_confidence(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        self._compare_warnings(
            old_plan=old_plan,
            new_plan=new_plan,
            changes=changes,
        )

        return self._build_response(
            league_member_id=new_plan.league_member_id,
            changes=changes,
        )

    @staticmethod
    def _compare_formation(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        if old_plan.formation == new_plan.formation:
            return

        changes.append(
            PlanChange(
                change_type="formation_changed",
                severity="high",
                title="Cambio de formación",
                message=(
                    "El entrenador recomienda modificar "
                    "la formación del equipo."
                ),
                old_value=old_plan.formation,
                new_value=new_plan.formation,
            )
        )

    @staticmethod
    def _compare_lineup(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        old_players = {
            player.player_id: player.player_name
            for player in old_plan.starting_lineup
        }

        new_players = {
            player.player_id: player.player_name
            for player in new_plan.starting_lineup
        }

        players_out = [
            name
            for player_id, name in old_players.items()
            if player_id not in new_players
        ]

        players_in = [
            name
            for player_id, name in new_players.items()
            if player_id not in old_players
        ]

        if not players_out and not players_in:
            return

        message_parts: list[str] = []

        if players_out:
            message_parts.append(
                "Salen: " + ", ".join(players_out) + "."
            )

        if players_in:
            message_parts.append(
                "Entran: " + ", ".join(players_in) + "."
            )

        changes.append(
            PlanChange(
                change_type="lineup_changed",
                severity="high",
                title="Cambios en el once titular",
                message=" ".join(message_parts),
                old_value=players_out,
                new_value=players_in,
            )
        )

    @staticmethod
    def _compare_captain(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        old_captain_id = (
            old_plan.captain.player_id
            if old_plan.captain is not None
            else None
        )

        new_captain_id = (
            new_plan.captain.player_id
            if new_plan.captain is not None
            else None
        )

        if old_captain_id == new_captain_id:
            return

        old_name = (
            old_plan.captain.player_name
            if old_plan.captain is not None
            else None
        )

        new_name = (
            new_plan.captain.player_name
            if new_plan.captain is not None
            else None
        )

        severity: PlanChangeSeverity = (
            "critical"
            if new_plan.captain is None
            else "high"
        )

        message = (
            f"El nuevo capitán recomendado es {new_name}."
            if new_name is not None
            else "No existe un capitán válido disponible."
        )

        changes.append(
            PlanChange(
                change_type="captain_changed",
                severity=severity,
                title="Cambio de capitán",
                message=message,
                old_value=old_name,
                new_value=new_name,
            )
        )

    @staticmethod
    def _compare_goalscorer(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        old_goalscorer_id = (
            old_plan.goalscorer.player_id
            if old_plan.goalscorer is not None
            else None
        )

        new_goalscorer_id = (
            new_plan.goalscorer.player_id
            if new_plan.goalscorer is not None
            else None
        )

        if old_goalscorer_id == new_goalscorer_id:
            return

        old_name = (
            old_plan.goalscorer.player_name
            if old_plan.goalscorer is not None
            else None
        )

        new_name = (
            new_plan.goalscorer.player_name
            if new_plan.goalscorer is not None
            else None
        )

        changes.append(
            PlanChange(
                change_type="goalscorer_changed",
                severity="medium",
                title="Cambio de goleador",
                message=(
                    f"El nuevo goleador recomendado es {new_name}."
                    if new_name is not None
                    else "No existe un goleador válido disponible."
                ),
                old_value=old_name,
                new_value=new_name,
            )
        )

    @staticmethod
    def _compare_transfers(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        old_transfers = {
            (
                transfer.sold_player.player_id,
                transfer.purchased_player.player_id,
            ): (
                f"Vender {transfer.sold_player.player_name} "
                f"y comprar {transfer.purchased_player.player_name}"
            )
            for transfer in old_plan.recommended_transfers
        }

        new_transfers = {
            (
                transfer.sold_player.player_id,
                transfer.purchased_player.player_id,
            ): (
                f"Vender {transfer.sold_player.player_name} "
                f"y comprar {transfer.purchased_player.player_name}"
            )
            for transfer in new_plan.recommended_transfers
        }

        removed = [
            description
            for key, description in old_transfers.items()
            if key not in new_transfers
        ]

        added = [
            description
            for key, description in new_transfers.items()
            if key not in old_transfers
        ]

        if not removed and not added:
            return

        message_parts: list[str] = []

        if removed:
            message_parts.append(
                "Operaciones retiradas: "
                + "; ".join(removed)
                + "."
            )

        if added:
            message_parts.append(
                "Nuevas operaciones: "
                + "; ".join(added)
                + "."
            )

        changes.append(
            PlanChange(
                change_type="transfers_changed",
                severity="high",
                title="Cambios en el mercado",
                message=" ".join(message_parts),
                old_value=removed,
                new_value=added,
            )
        )

    @staticmethod
    def _compare_sales(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        old_sales = {
            player.player_id: player.player_name
            for player in old_plan.recommended_sales
        }

        new_sales = {
            player.player_id: player.player_name
            for player in new_plan.recommended_sales
        }

        removed = [
            name
            for player_id, name in old_sales.items()
            if player_id not in new_sales
        ]

        added = [
            name
            for player_id, name in new_sales.items()
            if player_id not in old_sales
        ]

        if not removed and not added:
            return

        changes.append(
            PlanChange(
                change_type="sales_changed",
                severity="medium",
                title="Cambios en las ventas recomendadas",
                message=(
                    "Ha cambiado la lista de jugadores "
                    "recomendados para vender."
                ),
                old_value=removed,
                new_value=added,
            )
        )

    @staticmethod
    def _compare_expected_points(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        difference = (
            new_plan.expected_points
            - old_plan.expected_points
        )

        if abs(difference) < 5:
            return

        severity: PlanChangeSeverity = (
            "high"
            if difference < 0
            else "medium"
        )

        direction = (
            "aumenta"
            if difference > 0
            else "disminuye"
        )

        changes.append(
            PlanChange(
                change_type="expected_points_changed",
                severity=severity,
                title="Cambio en los puntos esperados",
                message=(
                    f"La previsión {direction} "
                    f"{abs(difference)} puntos."
                ),
                old_value=old_plan.expected_points,
                new_value=new_plan.expected_points,
            )
        )

    @staticmethod
    def _compare_confidence(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        difference = round(
            new_plan.confidence - old_plan.confidence,
            2,
        )

        if abs(difference) < 0.15:
            return

        changes.append(
            PlanChange(
                change_type="confidence_changed",
                severity="low",
                title="Cambio en la confianza del plan",
                message=(
                    "La confianza general del plan "
                    "ha cambiado significativamente."
                ),
                old_value=old_plan.confidence,
                new_value=new_plan.confidence,
            )
        )

    @staticmethod
    def _compare_warnings(
        *,
        old_plan: CoachPlanResponse,
        new_plan: CoachPlanResponse,
        changes: list[PlanChange],
    ) -> None:
        old_warnings = set(old_plan.warnings)
        new_warnings = set(new_plan.warnings)

        resolved = sorted(
            old_warnings - new_warnings
        )

        added = sorted(
            new_warnings - old_warnings
        )

        if resolved:
            changes.append(
                PlanChange(
                    change_type="warnings_resolved",
                    severity="low",
                    title="Alertas resueltas",
                    message=(
                        "Se han resuelto algunas alertas "
                        "del plan anterior."
                    ),
                    old_value=resolved,
                    new_value=[],
                )
            )

        if added:
            changes.append(
                PlanChange(
                    change_type="warnings_added",
                    severity="critical",
                    title="Nuevas alertas importantes",
                    message=" ".join(added),
                    old_value=[],
                    new_value=added,
                )
            )

    def _build_response(
        self,
        *,
        league_member_id: int,
        changes: list[PlanChange],
    ) -> CoachPlanDiffResponse:
        highest_severity = self._get_highest_severity(
            changes
        )

        ordered_changes = sorted(
            changes,
            key=lambda change: (
                -self.SEVERITY_ORDER[change.severity],
                change.change_type,
            ),
        )

        return CoachPlanDiffResponse(
            league_member_id=league_member_id,
            has_changes=bool(ordered_changes),
            changes_count=len(ordered_changes),
            highest_severity=highest_severity,
            changes=ordered_changes,
        )

    def _get_highest_severity(
        self,
        changes: list[PlanChange],
    ) -> PlanChangeSeverity | None:
        if not changes:
            return None

        return max(
            (
                change.severity
                for change in changes
            ),
            key=lambda severity: (
                self.SEVERITY_ORDER[severity]
            ),
        )