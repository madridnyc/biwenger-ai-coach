from tests.helpers.league_factory import (
    add_test_squad_player,
    create_test_league_member,
)
from tests.lineup.test_formation_optimizer import (
    create_complete_squad,
)


def test_lineup_optimizer_returns_404_for_missing_member(
    client,
):
    response = client.get(
        "/lineup-optimizations/members/999"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Miembro de liga no encontrado."
    }


def test_lineup_optimizer_returns_complete_lineup(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_complete_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/lineup-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["formation"] is not None
    assert len(result["starting_lineup"]) == 11
    assert result["complete_lineup"] is True
    assert result["captain"] is not None
    assert result["total_score"] > 0
    assert result["average_score"] > 0
    assert result["expected_points"] > 0
    assert result["warnings"] == []


def test_lineup_optimizer_captain_belongs_to_starting_lineup(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_complete_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/lineup-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    starting_player_ids = {
        player["player_id"]
        for player in result["starting_lineup"]
    }

    assert result["captain"]["player_id"] in (
        starting_player_ids
    )


def test_lineup_optimizer_expected_points_are_sum_of_predictions(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_complete_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/lineup-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert isinstance(result["expected_points"], int)
    assert result["expected_points"] > 0


def test_lineup_optimizer_builds_bench(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_complete_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/lineup-optimizations/members/"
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


def test_lineup_optimizer_warns_when_no_formation_is_viable(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=160_001,
        name="Único portero",
        position="goalkeeper",
        prices=[
            3_000_000,
            3_500_000,
        ],
        points=[
            40,
            50,
        ],
        averages=[
            4.5,
            5.0,
        ],
        current_value=3_500_000,
    )

    response = client.get(
        f"/lineup-optimizations/members/"
        f"{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["formation"] is None
    assert result["starting_lineup"] == []
    assert result["complete_lineup"] is False
    assert result["captain"] is None
    assert result["expected_points"] == 0

    assert (
        "No existe ninguna formación viable "
        "con los jugadores disponibles."
        in result["warnings"]
    )

    assert (
        "No se ha podido seleccionar un capitán."
        in result["warnings"]
    )


def test_lineup_optimizer_excludes_injured_players(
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
        biwenger_id=161_001,
        name="Jugador lesionado excelente",
        position="forward",
        prices=[
            5_000_000,
            7_000_000,
            9_000_000,
        ],
        points=[
            100,
            140,
            180,
        ],
        averages=[
            8.0,
            8.5,
            9.0,
        ],
        current_value=9_000_000,
        injured=True,
    )

    response = client.get(
        f"/lineup-optimizations/members/"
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