from copy import deepcopy

from app.models.decision_memory import DecisionMemory
from app.services.memory import DecisionMemoryService
from app.services.planning import (
    AnalysisPlanner,
    CoachPlanCache,
    PlanDiffService,
)
from tests.helpers.league_factory import (
    create_test_league_member,
)
from tests.lineup.test_formation_optimizer import (
    create_complete_squad,
)


def create_plan_and_member(
    db_session,
):
    CoachPlanCache.clear()

    league_member = create_test_league_member(
        db_session
    )

    create_complete_squad(
        db_session,
        league_member,
    )

    planner = AnalysisPlanner()

    plan = planner.run_for_member(
        db_session,
        league_member_id=league_member.id,
    )

    assert plan is not None

    return league_member, plan


def test_decision_memory_records_first_plan(
    db_session,
):
    league_member, plan = create_plan_and_member(
        db_session
    )

    diff = PlanDiffService().compare(
        old_plan=None,
        new_plan=plan,
    )

    service = DecisionMemoryService()

    memories = service.record_diff(
        db_session,
        plan=plan,
        diff=diff,
    )

    assert len(memories) == 1

    memory = memories[0]

    assert memory.league_member_id == (
        league_member.id
    )
    assert memory.decision_type == "plan_created"
    assert memory.action == "review_plan"
    assert memory.user_response == "pending"
    assert memory.outcome == "pending"
    assert memory.source == "automatic_coach"

    stored_memory = db_session.get(
        DecisionMemory,
        memory.id,
    )

    assert stored_memory is not None


def test_decision_memory_ignores_low_severity_by_default(
    db_session,
):
    _, old_plan = create_plan_and_member(
        db_session
    )

    new_plan = deepcopy(old_plan)
    new_plan.confidence = min(
        old_plan.confidence + 0.20,
        1.0,
    )

    diff = PlanDiffService().compare(
        old_plan=old_plan,
        new_plan=new_plan,
    )

    service = DecisionMemoryService()

    memories = service.record_diff(
        db_session,
        plan=new_plan,
        diff=diff,
    )

    assert memories == []


def test_decision_memory_can_record_low_severity(
    db_session,
):
    _, old_plan = create_plan_and_member(
        db_session
    )

    new_plan = deepcopy(old_plan)

    if old_plan.confidence <= 0.79:
        new_plan.confidence = (
            old_plan.confidence + 0.20
        )
    else:
        new_plan.confidence = (
            old_plan.confidence - 0.20
        )

    diff = PlanDiffService().compare(
        old_plan=old_plan,
        new_plan=new_plan,
    )

    service = DecisionMemoryService()

    memories = service.record_diff(
        db_session,
        plan=new_plan,
        diff=diff,
        minimum_severity="low",
    )

    assert len(memories) == 1
    assert memories[0].decision_type == (
        "confidence_changed"
    )


def test_decision_memory_updates_user_response(
    db_session,
):
    _, plan = create_plan_and_member(
        db_session
    )

    diff = PlanDiffService().compare(
        old_plan=None,
        new_plan=plan,
    )

    service = DecisionMemoryService()

    memories = service.record_diff(
        db_session,
        plan=plan,
        diff=diff,
    )

    memory = service.update_user_response(
        db_session,
        memory_id=memories[0].id,
        user_response="accepted",
    )

    assert memory is not None
    assert memory.user_response == "accepted"
    assert memory.responded_at is not None


def test_decision_memory_evaluates_outcome(
    db_session,
):
    _, plan = create_plan_and_member(
        db_session
    )

    diff = PlanDiffService().compare(
        old_plan=None,
        new_plan=plan,
    )

    service = DecisionMemoryService()

    memories = service.record_diff(
        db_session,
        plan=plan,
        diff=diff,
    )

    memory = service.evaluate_outcome(
        db_session,
        memory_id=memories[0].id,
        outcome="positive",
        actual_impact=8.5,
    )

    assert memory is not None
    assert memory.outcome == "positive"
    assert memory.actual_impact == 8.5
    assert memory.evaluated_at is not None


def test_decision_memory_lists_member_history(
    db_session,
):
    league_member, plan = create_plan_and_member(
        db_session
    )

    diff = PlanDiffService().compare(
        old_plan=None,
        new_plan=plan,
    )

    service = DecisionMemoryService()

    service.record_diff(
        db_session,
        plan=plan,
        diff=diff,
    )

    history = service.get_for_member(
        db_session,
        league_member_id=league_member.id,
    )

    assert len(history) == 1
    assert history[0].league_member_id == (
        league_member.id
    )

    pending = service.get_pending_for_member(
        db_session,
        league_member_id=league_member.id,
    )

    assert len(pending) == 1
    assert pending[0].user_response == "pending"