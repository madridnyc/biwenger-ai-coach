from tests.helpers.league_factory import (
    add_test_squad_player,
    create_test_league_member,
)


def add_position_players(
    db_session,
    *,
    league_member,
    position: str,
    count: int,
    starting_biwenger_id: int,
    base_score: int = 50,
):
    for index in range(count):
        add_test_squad_player(
            db_session,
            league_member=league_member,
            biwenger_id=starting_biwenger_id + index,
            name=f"{position} {index + 1}",
            position=position,
            prices=[
                3_000_000 + index * 100_000,
                3_500_000 + index * 100_000,
            ],
            points=[
                base_score + index * 5,
                base_score + 10 + index * 5,
            ],
            averages=[
                5.0 + index * 0.1,
                5.5 + index * 0.1,
            ],
            current_value=(
                3_500_000 + index * 100_000
            ),
        )


def create_complete_squad(
    db_session,
    league_member,
):
    add_position_players(
        db_session,
        league_member=league_member,
        position="goalkeeper",
        count=2,
        starting_biwenger_id=110_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="defender",
        count=5,
        starting_biwenger_id=111_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="midfielder",
        count=5,
        starting_biwenger_id=112_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="forward",
        count=3,
        starting_biwenger_id=113_000,
    )


def test_formation_optimizer_returns_404_for_missing_member(
    client,
):
    response = client.get(
        "/formation-optimizations/members/999"
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Miembro de liga no encontrado."
    }


def test_formation_optimizer_selects_viable_formation(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_complete_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/formation-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["selected_formation"] is not None
    assert len(result["starting_lineup"]) == 11
    assert result["total_score"] > 0
    assert result["average_score"] > 0

    positions = [
        player["position"]
        for player in result["starting_lineup"]
    ]

    assert positions.count("goalkeeper") == 1


def test_formation_optimizer_returns_highest_scoring_formation(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_complete_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/formation-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    viable_formations = [
        formation
        for formation in result["evaluated_formations"]
        if formation["viable"]
    ]

    highest_total_score = max(
        formation["total_score"]
        for formation in viable_formations
    )

    assert result["total_score"] == highest_total_score


def test_formation_optimizer_marks_unavailable_formations(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    add_position_players(
        db_session,
        league_member=league_member,
        position="goalkeeper",
        count=1,
        starting_biwenger_id=120_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="defender",
        count=3,
        starting_biwenger_id=121_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="midfielder",
        count=4,
        starting_biwenger_id=122_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="forward",
        count=3,
        starting_biwenger_id=123_000,
    )

    response = client.get(
        f"/formation-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    formations = {
        formation["formation"]: formation
        for formation in result["evaluated_formations"]
    }

    assert formations["3-4-3"]["viable"] is True
    assert formations["4-4-2"]["viable"] is False
    assert formations["5-3-2"]["viable"] is False

    assert result["selected_formation"] == "3-4-3"


def test_formation_optimizer_returns_no_lineup_when_none_viable(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    add_position_players(
        db_session,
        league_member=league_member,
        position="goalkeeper",
        count=1,
        starting_biwenger_id=130_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="defender",
        count=2,
        starting_biwenger_id=131_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="midfielder",
        count=2,
        starting_biwenger_id=132_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="forward",
        count=1,
        starting_biwenger_id=133_000,
    )

    response = client.get(
        f"/formation-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["selected_formation"] is None
    assert result["starting_lineup"] == []
    assert result["total_score"] == 0
    assert result["average_score"] == 0.0


def test_formation_optimizer_builds_bench(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_complete_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/formation-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert len(result["starting_lineup"]) == 11
    assert len(result["bench"]) == 4

    starting_ids = {
        player["squad_player_id"]
        for player in result["starting_lineup"]
    }

    bench_ids = {
        player["squad_player_id"]
        for player in result["bench"]
    }

    assert starting_ids.isdisjoint(bench_ids)


def test_formation_optimizer_excludes_injured_players(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_complete_squad(
        db_session,
        league_member,
    )

    injured_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=140_001,
        name="Delantero lesionado excelente",
        position="forward",
        prices=[
            5_000_000,
            6_000_000,
        ],
        points=[
            100,
            140,
        ],
        averages=[
            8.0,
            9.0,
        ],
        current_value=6_000_000,
        injured=True,
    )

    response = client.get(
        f"/formation-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    lineup_ids = {
        player["squad_player_id"]
        for player in result["starting_lineup"]
    }

    bench_ids = {
        player["squad_player_id"]
        for player in result["bench"]
    }

    assert injured_player.id not in lineup_ids
    assert injured_player.id not in bench_ids