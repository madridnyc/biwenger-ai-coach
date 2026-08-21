from copy import deepcopy

import pytest

from app.services.planning import (
    AnalysisPlanner,
    PlanDiffService,
)
from tests.helpers.league_factory import (
    create_test_league_member,
)
from tests.lineup.test_formation_optimizer import (
    create_complete_squad,
)


def create_test_plan(
    db_session,
):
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

    return plan


def test_plan_diff_detects_first_plan(
    db_session,
):
    new_plan = create_test_plan(db_session)

    service = PlanDiffService()

    result = service.compare(
        old_plan=None,
        new_plan=new_plan,
    )

    assert result.has_changes is True
    assert result.changes_count == 1
    assert result.highest_severity == "medium"

    assert result.changes[0].change_type == (
        "plan_created"
    )


def test_plan_diff_returns_no_changes_for_identical_plans(
    db_session,
):
    old_plan = create_test_plan(db_session)
    new_plan = deepcopy(old_plan)

    service = PlanDiffService()

    result = service.compare(
        old_plan=old_plan,
        new_plan=new_plan,
    )

    assert result.has_changes is False
    assert result.changes_count == 0
    assert result.highest_severity is None
    assert result.changes == []


def test_plan_diff_detects_formation_change(
    db_session,
):
    old_plan = create_test_plan(db_session)
    new_plan = deepcopy(old_plan)

    new_plan.formation = "3-5-2"

    service = PlanDiffService()

    result = service.compare(
        old_plan=old_plan,
        new_plan=new_plan,
    )

    change_types = {
        change.change_type
        for change in result.changes
    }

    assert "formation_changed" in change_types
    assert result.highest_severity == "high"


def test_plan_diff_detects_captain_change(
    db_session,
):
    old_plan = create_test_plan(db_session)
    new_plan = deepcopy(old_plan)

    assert old_plan.captain is not None
    assert old_plan.starting_lineup

    replacement = next(
        player
        for player in old_plan.starting_lineup
        if player.player_id
        != old_plan.captain.player_id
    )

    new_plan.captain.player_id = replacement.player_id
    new_plan.captain.player_name = replacement.player_name
    new_plan.captain.squad_player_id = (
        replacement.squad_player_id
    )

    service = PlanDiffService()

    result = service.compare(
        old_plan=old_plan,
        new_plan=new_plan,
    )

    captain_change = next(
        change
        for change in result.changes
        if change.change_type == "captain_changed"
    )

    assert captain_change.severity == "high"
    assert captain_change.new_value == (
        replacement.player_name
    )


def test_plan_diff_detects_expected_points_change(
    db_session,
):
    old_plan = create_test_plan(db_session)
    new_plan = deepcopy(old_plan)

    new_plan.expected_points += 10

    service = PlanDiffService()

    result = service.compare(
        old_plan=old_plan,
        new_plan=new_plan,
    )

    change_types = {
        change.change_type
        for change in result.changes
    }

    assert "expected_points_changed" in change_types


def test_plan_diff_ignores_small_points_change(
    db_session,
):
    old_plan = create_test_plan(db_session)
    new_plan = deepcopy(old_plan)

    new_plan.expected_points += 2

    service = PlanDiffService()

    result = service.compare(
        old_plan=old_plan,
        new_plan=new_plan,
    )

    change_types = {
        change.change_type
        for change in result.changes
    }

    assert "expected_points_changed" not in change_types


def test_plan_diff_detects_new_critical_warning(
    db_session,
):
    old_plan = create_test_plan(db_session)
    new_plan = deepcopy(old_plan)

    new_plan.warnings.append(
        "El capitán recomendado se ha lesionado."
    )

    service = PlanDiffService()

    result = service.compare(
        old_plan=old_plan,
        new_plan=new_plan,
    )

    warning_change = next(
        change
        for change in result.changes
        if change.change_type == "warnings_added"
    )

    assert warning_change.severity == "critical"
    assert result.highest_severity == "critical"


def test_plan_diff_rejects_plans_from_different_members(
    db_session,
):
    old_plan = create_test_plan(db_session)
    new_plan = deepcopy(old_plan)

    new_plan.league_member_id = (
        old_plan.league_member_id + 1
    )

    service = PlanDiffService()

    with pytest.raises(ValueError) as error:
        service.compare(
            old_plan=old_plan,
            new_plan=new_plan,
        )

    assert str(error.value) == (
        "Los planes pertenecen a miembros de liga diferentes."
    )