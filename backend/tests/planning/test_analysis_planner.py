from app.services.planning import (
    AnalysisPlanner,
    CoachPlanCache,
)
from tests.helpers.league_factory import (
    add_test_market_player,
    add_test_squad_player,
    create_test_league_member,
)
from tests.lineup.test_formation_optimizer import (
    add_position_players,
    create_complete_squad,
)


def test_analysis_planner_returns_none_for_missing_member(
    db_session,
):
    planner = AnalysisPlanner()

    result = planner.run_for_member(
        db_session,
        league_member_id=999,
    )

    assert result is None


def test_analysis_planner_generates_complete_plan(
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=10_000_000,
    )

    create_complete_squad(
        db_session,
        league_member,
    )

    planner = AnalysisPlanner()

    result = planner.run_for_member(
        db_session,
        league_member_id=league_member.id,
    )

    assert result is not None
    assert result.league_member_id == league_member.id
    assert result.formation is not None
    assert result.complete_lineup is True

    assert len(result.starting_lineup) == 11
    assert result.captain is not None
    assert result.goalscorer is not None

    assert result.expected_points > 0
    assert result.lineup_score > 0
    assert result.confidence > 0


def test_analysis_planner_selects_forward_as_goalscorer(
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

    result = planner.run_for_member(
        db_session,
        league_member_id=league_member.id,
    )

    assert result is not None
    assert result.goalscorer is not None
    assert result.goalscorer.position == "forward"


def test_analysis_planner_includes_transfer_recommendations(
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=10_000_000,
    )

    create_complete_squad(
        db_session,
        league_member,
    )

    weak_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=170_001,
        name="Jugador para sustituir",
        position="forward",
        prices=[
            8_000_000,
            6_000_000,
            4_000_000,
        ],
        points=[
            30,
            20,
            10,
        ],
        averages=[
            3.0,
            2.0,
            1.5,
        ],
        current_value=4_000_000,
        sell_price=4_000_000,
    )

    add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=170_002,
        name="Jugador recomendado",
        position="forward",
        prices=[
            3_000_000,
            4_000_000,
            5_000_000,
        ],
        points=[
            70,
            90,
            120,
        ],
        averages=[
            6.5,
            7.5,
            8.5,
        ],
        asking_price=6_000_000,
        external_id=170_100,
    )

    planner = AnalysisPlanner()

    result = planner.run_for_member(
        db_session,
        league_member_id=league_member.id,
    )

    assert result is not None

    assert any(
        recommendation.sold_player.player_id
        == weak_player.player_id
        for recommendation in result.recommended_transfers
    )


def test_analysis_planner_stores_plan_in_cache(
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

    generated_plan = planner.run_for_member(
        db_session,
        league_member_id=league_member.id,
    )

    cached_plan = CoachPlanCache.get(
        league_member.id
    )

    assert generated_plan is not None
    assert cached_plan is not None

    assert (
        cached_plan.league_member_id
        == generated_plan.league_member_id
    )

    assert (
        cached_plan.formation
        == generated_plan.formation
    )


def test_analysis_planner_run_all_generates_every_member_plan(
    db_session,
):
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

    add_position_players(
        db_session,
        league_member=second_member,
        position="goalkeeper",
        count=2,
        starting_biwenger_id=210_000,
    )

    add_position_players(
        db_session,
        league_member=second_member,
        position="defender",
        count=5,
        starting_biwenger_id=211_000,
    )

    add_position_players(
        db_session,
        league_member=second_member,
        position="midfielder",
        count=5,
        starting_biwenger_id=212_000,
    )

    add_position_players(
        db_session,
        league_member=second_member,
        position="forward",
        count=3,
        starting_biwenger_id=213_000,
    )

    planner = AnalysisPlanner()

    plans = planner.run_all(
        db_session
    )

    member_ids = {
        plan.league_member_id
        for plan in plans
    }

    assert first_member.id in member_ids
    assert second_member.id in member_ids