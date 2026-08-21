from datetime import datetime, timezone

from app.schemas.coach_notification import (
    CoachNotificationItem,
    CoachNotificationResponse,
    NotificationCategory,
)
from app.schemas.coach_plan_diff import (
    CoachPlanDiffResponse,
    PlanChange,
    PlanChangeSeverity,
)


class NotificationEngine:
    SEVERITY_ORDER = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4,
    }

    def build(
        self,
        *,
        diff: CoachPlanDiffResponse,
        minimum_severity: PlanChangeSeverity = "medium",
    ) -> CoachNotificationResponse:
        filtered_changes = [
            change
            for change in diff.changes
            if self._meets_minimum_severity(
                change.severity,
                minimum_severity,
            )
        ]

        filtered_changes.sort(
            key=lambda change: (
                -self.SEVERITY_ORDER[change.severity],
                change.change_type,
            )
        )

        notifications = [
            self._build_notification_item(change)
            for change in filtered_changes
        ]

        highest_severity = self._get_highest_severity(
            notifications
        )

        return CoachNotificationResponse(
            league_member_id=diff.league_member_id,
            generated_at=datetime.now(timezone.utc),
            should_notify=bool(notifications),
            minimum_severity=minimum_severity,
            notifications_count=len(notifications),
            highest_severity=highest_severity,
            title=self._build_title(
                notifications=notifications,
                highest_severity=highest_severity,
            ),
            summary=self._build_summary(notifications),
            notifications=notifications,
        )

    def _build_notification_item(
        self,
        change: PlanChange,
    ) -> CoachNotificationItem:
        category = self._get_category(
            change.change_type
        )

        instruction = self._build_instruction(
            change
        )

        return CoachNotificationItem(
            change_type=change.change_type,
            category=category,
            severity=change.severity,
            title=change.title,
            message=change.message,
            instruction=instruction,
            old_value=change.old_value,
            new_value=change.new_value,
        )

    @staticmethod
    def _get_category(
        change_type: str,
    ) -> NotificationCategory:
        categories: dict[str, NotificationCategory] = {
            "formation_changed": "lineup",
            "lineup_changed": "lineup",
            "captain_changed": "captain",
            "goalscorer_changed": "goalscorer",
            "transfers_changed": "market",
            "sales_changed": "market",
            "expected_points_changed": "performance",
            "confidence_changed": "performance",
            "warnings_added": "warning",
            "warnings_resolved": "warning",
            "plan_created": "general",
        }

        return categories.get(
            change_type,
            "general",
        )

    def _build_instruction(
        self,
        change: PlanChange,
    ) -> str:
        handlers = {
            "plan_created": self._instruction_plan_created,
            "formation_changed": self._instruction_formation,
            "lineup_changed": self._instruction_lineup,
            "captain_changed": self._instruction_captain,
            "goalscorer_changed": self._instruction_goalscorer,
            "transfers_changed": self._instruction_transfers,
            "sales_changed": self._instruction_sales,
            "expected_points_changed": (
                self._instruction_expected_points
            ),
            "confidence_changed": self._instruction_confidence,
            "warnings_added": self._instruction_warning_added,
            "warnings_resolved": self._instruction_warning_resolved,
        }

        handler = handlers.get(
            change.change_type,
            self._instruction_default,
        )

        return handler(change)

    @staticmethod
    def _instruction_plan_created(
        change: PlanChange,
    ) -> str:
        return (
            "Revisa el primer plan automático preparado "
            "por el entrenador."
        )

    @staticmethod
    def _instruction_formation(
        change: PlanChange,
    ) -> str:
        if change.new_value is None:
            return (
                "Revisa tu plantilla porque actualmente "
                "no existe una formación válida."
            )

        return (
            f"Cambia la formación a {change.new_value}."
        )

    @staticmethod
    def _instruction_lineup(
        change: PlanChange,
    ) -> str:
        players_out = (
            change.old_value
            if isinstance(change.old_value, list)
            else []
        )

        players_in = (
            change.new_value
            if isinstance(change.new_value, list)
            else []
        )

        parts: list[str] = []

        if players_out:
            parts.append(
                "Saca del once a "
                + ", ".join(
                    str(player)
                    for player in players_out
                )
                + "."
            )

        if players_in:
            parts.append(
                "Mete en el once a "
                + ", ".join(
                    str(player)
                    for player in players_in
                )
                + "."
            )

        return (
            " ".join(parts)
            if parts
            else "Revisa los cambios propuestos en el once."
        )

    @staticmethod
    def _instruction_captain(
        change: PlanChange,
    ) -> str:
        if change.new_value is None:
            return (
                "Selecciona un nuevo capitán antes del cierre "
                "de la jornada."
            )

        return (
            f"Pon a {change.new_value} como capitán."
        )

    @staticmethod
    def _instruction_goalscorer(
        change: PlanChange,
    ) -> str:
        if change.new_value is None:
            return (
                "Revisa la selección de goleador porque "
                "no hay una opción válida."
            )

        return (
            f"Pon a {change.new_value} como goleador."
        )

    @staticmethod
    def _instruction_transfers(
        change: PlanChange,
    ) -> str:
        added = (
            change.new_value
            if isinstance(change.new_value, list)
            else []
        )

        if not added:
            return (
                "No ejecutes las operaciones de mercado "
                "que ya no aparecen recomendadas."
            )

        return (
            "Valora estas nuevas operaciones: "
            + "; ".join(
                str(operation)
                for operation in added
            )
            + "."
        )

    @staticmethod
    def _instruction_sales(
        change: PlanChange,
    ) -> str:
        added = (
            change.new_value
            if isinstance(change.new_value, list)
            else []
        )

        if not added:
            return (
                "Revisa la lista anterior de ventas porque "
                "algunas recomendaciones han sido retiradas."
            )

        return (
            "Prioriza la venta de "
            + ", ".join(
                str(player)
                for player in added
            )
            + "."
        )

    @staticmethod
    def _instruction_expected_points(
        change: PlanChange,
    ) -> str:
        old_value = change.old_value
        new_value = change.new_value

        if (
            isinstance(old_value, (int, float))
            and isinstance(new_value, (int, float))
            and new_value < old_value
        ):
            return (
                "Revisa inmediatamente la alineación porque "
                "la previsión de puntos ha empeorado."
            )

        return (
            "Mantén el nuevo plan porque mejora "
            "la previsión de puntos."
        )

    @staticmethod
    def _instruction_confidence(
        change: PlanChange,
    ) -> str:
        return (
            "Revisa el nivel de confianza antes de ejecutar "
            "las recomendaciones menos seguras."
        )

    @staticmethod
    def _instruction_warning_added(
        change: PlanChange,
    ) -> str:
        return (
            "Revisa esta alerta antes de confirmar "
            "la alineación o realizar un fichaje."
        )

    @staticmethod
    def _instruction_warning_resolved(
        change: PlanChange,
    ) -> str:
        return (
            "La alerta anterior ya está resuelta; "
            "puedes seguir el plan actualizado."
        )

    @staticmethod
    def _instruction_default(
        change: PlanChange,
    ) -> str:
        return (
            "Revisa este cambio antes de tomar una decisión."
        )

    def _meets_minimum_severity(
        self,
        severity: PlanChangeSeverity,
        minimum_severity: PlanChangeSeverity,
    ) -> bool:
        return (
            self.SEVERITY_ORDER[severity]
            >= self.SEVERITY_ORDER[minimum_severity]
        )

    def _get_highest_severity(
        self,
        notifications: list[CoachNotificationItem],
    ) -> PlanChangeSeverity | None:
        if not notifications:
            return None

        return max(
            (
                notification.severity
                for notification in notifications
            ),
            key=lambda severity: (
                self.SEVERITY_ORDER[severity]
            ),
        )

    @staticmethod
    def _build_title(
        *,
        notifications: list[CoachNotificationItem],
        highest_severity: PlanChangeSeverity | None,
    ) -> str:
        if not notifications:
            return "Sin cambios importantes"

        if highest_severity == "critical":
            return "Acción urgente del entrenador"

        if highest_severity == "high":
            return "Nuevas decisiones importantes"

        if highest_severity == "medium":
            return "Nuevas recomendaciones"

        return "Actualización del plan"

    @staticmethod
    def _build_summary(
        notifications: list[CoachNotificationItem],
    ) -> str:
        if not notifications:
            return (
                "El plan actual continúa siendo válido "
                "y no requiere cambios."
            )

        categories = {
            notification.category
            for notification in notifications
        }

        parts: list[str] = []

        if "lineup" in categories:
            parts.append("cambios en la alineación")

        if "captain" in categories:
            parts.append("nuevo capitán")

        if "goalscorer" in categories:
            parts.append("nuevo goleador")

        if "market" in categories:
            parts.append("movimientos de mercado")

        if "performance" in categories:
            parts.append("cambios en la previsión")

        if "warning" in categories:
            parts.append("nuevas alertas")

        if "general" in categories:
            parts.append("nuevo plan disponible")

        if not parts:
            return (
                f"El entrenador ha detectado "
                f"{len(notifications)} cambio(s)."
            )

        return (
            "El entrenador ha detectado: "
            + ", ".join(parts)
            + "."
        )