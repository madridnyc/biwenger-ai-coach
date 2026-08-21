from app.schemas.coach_plan_diff import (
    CoachPlanDiffResponse,
    PlanChange,
)
from app.services.planning import NotificationEngine


def build_diff(
    *,
    changes: list[PlanChange],
) -> CoachPlanDiffResponse:
    severity_order = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4,
    }

    highest_severity = (
        max(
            (
                change.severity
                for change in changes
            ),
            key=lambda severity: severity_order[severity],
        )
        if changes
        else None
    )

    return CoachPlanDiffResponse(
        league_member_id=1,
        has_changes=bool(changes),
        changes_count=len(changes),
        highest_severity=highest_severity,
        changes=changes,
    )


def test_notification_engine_returns_empty_when_no_changes():
    engine = NotificationEngine()

    result = engine.build(
        diff=build_diff(changes=[]),
    )

    assert result.should_notify is False
    assert result.notifications_count == 0
    assert result.highest_severity is None
    assert result.title == "Sin cambios importantes"

    assert result.summary == (
        "El plan actual continúa siendo válido "
        "y no requiere cambios."
    )

    assert result.notifications == []


def test_notification_engine_filters_low_severity_by_default():
    engine = NotificationEngine()

    diff = build_diff(
        changes=[
            PlanChange(
                change_type="confidence_changed",
                severity="low",
                title="Cambio de confianza",
                message="La confianza ha cambiado.",
                old_value=0.50,
                new_value=0.70,
            )
        ]
    )

    result = engine.build(diff=diff)

    assert result.minimum_severity == "medium"
    assert result.should_notify is False
    assert result.notifications == []


def test_notification_engine_can_include_low_severity():
    engine = NotificationEngine()

    diff = build_diff(
        changes=[
            PlanChange(
                change_type="confidence_changed",
                severity="low",
                title="Cambio de confianza",
                message="La confianza ha cambiado.",
                old_value=0.50,
                new_value=0.70,
            )
        ]
    )

    result = engine.build(
        diff=diff,
        minimum_severity="low",
    )

    assert result.should_notify is True
    assert result.notifications_count == 1
    assert result.highest_severity == "low"


def test_notification_engine_builds_lineup_instruction():
    engine = NotificationEngine()

    diff = build_diff(
        changes=[
            PlanChange(
                change_type="lineup_changed",
                severity="high",
                title="Cambios en el once titular",
                message=(
                    "Sale Jugador A. Entra Jugador B."
                ),
                old_value=["Jugador A"],
                new_value=["Jugador B"],
            )
        ]
    )

    result = engine.build(diff=diff)

    notification = result.notifications[0]

    assert result.should_notify is True
    assert result.highest_severity == "high"
    assert result.title == "Nuevas decisiones importantes"

    assert notification.category == "lineup"
    assert notification.instruction == (
        "Saca del once a Jugador A. "
        "Mete en el once a Jugador B."
    )


def test_notification_engine_builds_captain_instruction():
    engine = NotificationEngine()

    diff = build_diff(
        changes=[
            PlanChange(
                change_type="captain_changed",
                severity="high",
                title="Cambio de capitán",
                message=(
                    "El nuevo capitán recomendado es Pedri."
                ),
                old_value="Bellingham",
                new_value="Pedri",
            )
        ]
    )

    result = engine.build(diff=diff)

    notification = result.notifications[0]

    assert notification.category == "captain"
    assert notification.instruction == (
        "Pon a Pedri como capitán."
    )


def test_notification_engine_builds_goalscorer_instruction():
    engine = NotificationEngine()

    diff = build_diff(
        changes=[
            PlanChange(
                change_type="goalscorer_changed",
                severity="medium",
                title="Cambio de goleador",
                message=(
                    "El nuevo goleador recomendado "
                    "es Lewandowski."
                ),
                old_value="Vinicius",
                new_value="Lewandowski",
            )
        ]
    )

    result = engine.build(diff=diff)

    notification = result.notifications[0]

    assert notification.category == "goalscorer"
    assert notification.instruction == (
        "Pon a Lewandowski como goleador."
    )


def test_notification_engine_builds_market_instruction():
    engine = NotificationEngine()

    diff = build_diff(
        changes=[
            PlanChange(
                change_type="transfers_changed",
                severity="high",
                title="Cambios en el mercado",
                message="Nueva operación disponible.",
                old_value=[],
                new_value=[
                    "Vender Isco y comprar Baena"
                ],
            )
        ]
    )

    result = engine.build(diff=diff)

    notification = result.notifications[0]

    assert notification.category == "market"

    assert notification.instruction == (
        "Valora estas nuevas operaciones: "
        "Vender Isco y comprar Baena."
    )


def test_notification_engine_prioritizes_critical_changes():
    engine = NotificationEngine()

    diff = build_diff(
        changes=[
            PlanChange(
                change_type="goalscorer_changed",
                severity="medium",
                title="Cambio de goleador",
                message="Nuevo goleador.",
                old_value="A",
                new_value="B",
            ),
            PlanChange(
                change_type="warnings_added",
                severity="critical",
                title="Nueva alerta",
                message="El capitán se ha lesionado.",
                old_value=[],
                new_value=[
                    "El capitán se ha lesionado."
                ],
            ),
            PlanChange(
                change_type="formation_changed",
                severity="high",
                title="Cambio de formación",
                message="Nueva formación.",
                old_value="4-4-2",
                new_value="4-3-3",
            ),
        ]
    )

    result = engine.build(diff=diff)

    assert result.notifications_count == 3
    assert result.highest_severity == "critical"
    assert result.title == "Acción urgente del entrenador"

    assert result.notifications[0].severity == "critical"
    assert result.notifications[1].severity == "high"
    assert result.notifications[2].severity == "medium"


def test_notification_engine_builds_combined_summary():
    engine = NotificationEngine()

    diff = build_diff(
        changes=[
            PlanChange(
                change_type="lineup_changed",
                severity="high",
                title="Nuevo once",
                message="Cambios en el once.",
                old_value=["A"],
                new_value=["B"],
            ),
            PlanChange(
                change_type="captain_changed",
                severity="high",
                title="Nuevo capitán",
                message="Cambia el capitán.",
                old_value="C",
                new_value="D",
            ),
            PlanChange(
                change_type="transfers_changed",
                severity="high",
                title="Nueva compra",
                message="Nueva operación.",
                old_value=[],
                new_value=["Comprar E"],
            ),
        ]
    )

    result = engine.build(diff=diff)

    assert result.summary == (
        "El entrenador ha detectado: "
        "cambios en la alineación, "
        "nuevo capitán, "
        "movimientos de mercado."
    )