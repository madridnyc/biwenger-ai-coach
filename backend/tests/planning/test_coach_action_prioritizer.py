from app.models.decision_memory import DecisionMemory
from app.schemas.coach_plan_diff import (
    CoachPlanDiffResponse,
    PlanChange,
)
from app.services.planning import (
    AnalysisPlanner,
    CoachActionPrioritizer,
    NotificationEngine,
)
from tests.helpers.league_factory import (
    create_test_league_member,
)
from tests.lineup.test_formation_optimizer import (
    create_complete_squad,
)


def create_plan(
    db_session,
):
    league_member = create_test_league_member(
        db_session
    )

    create_complete_squad(
        db_session,
        league_member,
    )

    plan = AnalysisPlanner().run_for_member(
        db_session,
        league_member_id=league_member.id,
    )

    assert plan is not None

    return league_member, plan


def create_diff(
    league_member_id: int,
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
            key=lambda severity: (
                severity_order[severity]
            ),
        )
        if changes
        else None
    )

    return CoachPlanDiffResponse(
        league_member_id=league_member_id,
        has_changes=bool(changes),
        changes_count=len(changes),
        highest_severity=highest_severity,
        changes=changes,
    )


def test_prioritizer_returns_empty_without_notifications(
    db_session,
):
    league_member, plan = create_plan(db_session)

    diff = create_diff(
        league_member.id,
        [],
    )

    notification = NotificationEngine().build(
        diff=diff,
    )

    result = CoachActionPrioritizer().prioritize(
        db_session,
        plan=plan,
        notification=notification,
    )

    assert result.league_member_id == league_member.id
    assert result.actions_count == 0
    assert result.highest_priority_score is None
    assert result.top_actions == []


def test_prioritizer_orders_critical_before_high(
    db_session,
):
    league_member, plan = create_plan(db_session)

    diff = create_diff(
        league_member.id,
        [
            PlanChange(
                change_type="captain_changed",
                severity="high",
                title="Cambio de capitán",
                message="Nuevo capitán recomendado.",
                old_value="Jugador A",
                new_value="Jugador B",
            ),
            PlanChange(
                change_type="warnings_added",
                severity="critical",
                title="Alerta crítica",
                message="Existe una alerta urgente.",
                old_value=[],
                new_value=["Jugador lesionado"],
            ),
        ],
    )

    notification = NotificationEngine().build(
        diff=diff,
    )

    result = CoachActionPrioritizer().prioritize(
        db_session,
        plan=plan,
        notification=notification,
    )

    assert result.actions_count == 2

    assert result.top_actions[0].rank == 1
    assert result.top_actions[0].urgency == "critical"

    assert (
        result.top_actions[0].priority_score
        >= result.top_actions[1].priority_score
    )


def test_prioritizer_respects_maximum_actions(
    db_session,
):
    league_member, plan = create_plan(db_session)

    changes = [
        PlanChange(
            change_type="captain_changed",
            severity="high",
            title="Cambiar capitán",
            message="Cambio de capitán.",
            old_value="A",
            new_value="B",
        ),
        PlanChange(
            change_type="goalscorer_changed",
            severity="medium",
            title="Cambiar goleador",
            message="Cambio de goleador.",
            old_value="C",
            new_value="D",
        ),
        PlanChange(
            change_type="formation_changed",
            severity="high",
            title="Cambiar formación",
            message="Cambio de formación.",
            old_value="4-4-2",
            new_value="4-3-3",
        ),
    ]

    notification = NotificationEngine().build(
        diff=create_diff(
            league_member.id,
            changes,
        ),
    )

    result = CoachActionPrioritizer().prioritize(
        db_session,
        plan=plan,
        notification=notification,
        maximum_actions=2,
    )

    assert result.actions_count == 2
    assert result.maximum_actions == 2
    assert len(result.top_actions) == 2

    assert result.top_actions[0].rank == 1
    assert result.top_actions[1].rank == 2


def test_prioritizer_extracts_captain_player(
    db_session,
):
    league_member, plan = create_plan(db_session)

    assert plan.captain is not None

    notification = NotificationEngine().build(
        diff=create_diff(
            league_member.id,
            [
                PlanChange(
                    change_type="captain_changed",
                    severity="high",
                    title="Cambio de capitán",
                    message="Nuevo capitán.",
                    old_value="Anterior",
                    new_value=plan.captain.player_name,
                )
            ],
        ),
    )

    result = CoachActionPrioritizer().prioritize(
        db_session,
        plan=plan,
        notification=notification,
    )

    action = result.top_actions[0]

    assert action.player_id == plan.captain.player_id
    assert action.player_name == plan.captain.player_name
    assert action.action_type == "captain_changed"


def test_prioritizer_calculates_expected_points_impact(
    db_session,
):
    league_member, plan = create_plan(db_session)

    notification = NotificationEngine().build(
        diff=create_diff(
            league_member.id,
            [
                PlanChange(
                    change_type="expected_points_changed",
                    severity="medium",
                    title="Cambio de puntos",
                    message="Mejora la previsión.",
                    old_value=70,
                    new_value=82,
                )
            ],
        ),
    )

    result = CoachActionPrioritizer().prioritize(
        db_session,
        plan=plan,
        notification=notification,
    )

    action = result.top_actions[0]

    assert action.expected_impact == 12.0
    assert action.priority_score > 0


def test_prioritizer_uses_positive_memory_history(
    db_session,
):
    league_member, plan = create_plan(db_session)

    positive_memory = DecisionMemory(
        league_member_id=league_member.id,
        recommendation_id=None,
        player_id=None,
        decision_type="captain_changed",
        action="change_captain",
        source="automatic_coach",
        user_response="accepted",
        outcome="positive",
        confidence=0.8,
        expected_impact=8.0,
        actual_impact=10.0,
        title="Cambio acertado",
        reason="El cambio de capitán produjo más puntos.",
        context_data=None,
    )

    db_session.add(positive_memory)
    db_session.commit()

    notification = NotificationEngine().build(
        diff=create_diff(
            league_member.id,
            [
                PlanChange(
                    change_type="captain_changed",
                    severity="high",
                    title="Cambio de capitán",
                    message="Nuevo capitán.",
                    old_value="A",
                    new_value="B",
                )
            ],
        ),
    )

    prioritizer = CoachActionPrioritizer()

    result = prioritizer.prioritize(
        db_session,
        plan=plan,
        notification=notification,
    )

    assert result.actions_count == 1

    action = result.top_actions[0]

    assert action.priority_score > 0
    assert action.urgency == "high"


def test_prioritizer_includes_related_lineup_players(
    db_session,
):
    league_member, plan = create_plan(db_session)

    notification = NotificationEngine().build(
        diff=create_diff(
            league_member.id,
            [
                PlanChange(
                    change_type="lineup_changed",
                    severity="high",
                    title="Cambios en el once",
                    message="Salen A y B. Entran C y D.",
                    old_value=["Jugador A", "Jugador B"],
                    new_value=["Jugador C", "Jugador D"],
                )
            ],
        ),
    )

    result = CoachActionPrioritizer().prioritize(
        db_session,
        plan=plan,
        notification=notification,
    )

    action = result.top_actions[0]

    assert action.related_players == [
        "Jugador A",
        "Jugador B",
        "Jugador C",
        "Jugador D",
    ]