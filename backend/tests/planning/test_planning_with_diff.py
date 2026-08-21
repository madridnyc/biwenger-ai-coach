from app.models.player import Player
from app.services.planning import (
    AnalysisPlanner,
    CoachPlanCache,
)
from tests.helpers.league_factory import (
    create_test_league_member,
)
from tests.lineup.test_formation_optimizer import (
    create_complete_squad,
)


def test_first_planning_run_returns_plan_created_diff(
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

    result = planner.run_for_member_with_diff(
        db_session,
        league_member_id=league_member.id,
    )

    assert result is not None

    assert result.plan.league_member_id == (
        league_member.id
    )

    assert result.diff.has_changes is True
    assert result.diff.changes_count == 1
    assert result.diff.highest_severity == "medium"

    assert result.diff.changes[0].change_type == (
        "plan_created"
    )


def test_second_identical_run_returns_no_changes(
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

    first_result = planner.run_for_member_with_diff(
        db_session,
        league_member_id=league_member.id,
    )

    second_result = planner.run_for_member_with_diff(
        db_session,
        league_member_id=league_member.id,
    )

    assert first_result is not None
    assert second_result is not None

    assert second_result.diff.has_changes is False
    assert second_result.diff.changes_count == 0
    assert second_result.diff.highest_severity is None
    assert second_result.diff.changes == []


def test_planning_detects_changes_after_player_injury(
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

    first_result = planner.run_for_member_with_diff(
        db_session,
        league_member_id=league_member.id,
    )

    assert first_result is not None
    assert first_result.plan.captain is not None

    captain_player = db_session.get(
        Player,
        first_result.plan.captain.player_id,
    )

    assert captain_player is not None

    captain_player.injured = True

    db_session.commit()

    second_result = planner.run_for_member_with_diff(
        db_session,
        league_member_id=league_member.id,
    )

    assert second_result is not None
    assert second_result.diff.has_changes is True

    change_types = {
        change.change_type
        for change in second_result.diff.changes
    }

    assert "lineup_changed" in change_types
    assert "captain_changed" in change_types


def test_planning_updates_cached_plan_after_comparison(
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

    result = planner.run_for_member_with_diff(
        db_session,
        league_member_id=league_member.id,
    )

    assert result is not None

    cached_plan = CoachPlanCache.get(
        league_member.id
    )

    assert cached_plan is not None
    assert cached_plan.generated_at == (
        result.plan.generated_at
    )
    assert cached_plan.formation == (
        result.plan.formation
    )


def test_run_all_with_diff_generates_results(
    db_session,
):
    CoachPlanCache.clear()

    first_member = create_test_league_member(
        db_session,
        competition_external_suffix=1,
    )

    second_member = create_test_league_member(
        db_session,
        competition_external_suffix=2,
    )

    create_complete_squad(
        db_session,
        first_member,
    )

    from tests.lineup.test_formation_optimizer import (
        add_position_players,
    )

    add_position_players(
        db_session,
        league_member=second_member,
        position="goalkeeper",
        count=2,
        starting_biwenger_id=310_000,
    )

    add_position_players(
        db_session,
        league_member=second_member,
        position="defender",
        count=5,
        starting_biwenger_id=311_000,
    )

    add_position_players(
        db_session,
        league_member=second_member,
        position="midfielder",
        count=5,
        starting_biwenger_id=312_000,
    )

    add_position_players(
        db_session,
        league_member=second_member,
        position="forward",
        count=3,
        starting_biwenger_id=313_000,
    )

    planner = AnalysisPlanner()

    results = planner.run_all_with_diff(
        db_session
    )

    member_ids = {
        result.plan.league_member_id
        for result in results
    }

    assert first_member.id in member_ids
    assert second_member.id in member_ids

    assert all(
        result.diff.has_changes
        for result in results
    )