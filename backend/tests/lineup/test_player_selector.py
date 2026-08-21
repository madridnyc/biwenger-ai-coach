from tests.helpers.league_factory import (
    add_test_squad_player,
    create_test_league_member,
)


def test_player_selector_returns_404_for_missing_member(client):
    response = client.get(
        "/lineup-selection/members/999"
        "?position=midfielder"
        "&count=2"
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Miembro de liga no encontrado."
    }


def test_player_selector_returns_best_players(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=101_001,
        name="Centrocampista excelente",
        position="midfielder",
        prices=[
            4_000_000,
            5_000_000,
            6_000_000,
        ],
        points=[
            70,
            100,
            130,
        ],
        averages=[
            6.5,
            7.5,
            8.5,
        ],
        current_value=6_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=101_002,
        name="Centrocampista medio",
        position="midfielder",
        prices=[
            4_000_000,
            4_500_000,
            5_000_000,
        ],
        points=[
            40,
            50,
            60,
        ],
        averages=[
            4.5,
            5.0,
            5.5,
        ],
        current_value=5_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=101_003,
        name="Centrocampista débil",
        position="midfielder",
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
    )

    response = client.get(
        f"/lineup-selection/members/{league_member.id}"
        "?position=midfielder"
        "&count=2"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["requested_count"] == 2
    assert result["selected_count"] == 2

    players = result["selected_players"]

    assert players[0]["player_name"] == (
        "Centrocampista excelente"
    )

    assert players[0]["score"] >= players[1]["score"]


def test_player_selector_filters_by_position(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=102_001,
        name="Portero",
        position="goalkeeper",
        prices=[3_000_000, 3_500_000],
        points=[40, 50],
        averages=[4.5, 5.0],
        current_value=3_500_000,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=102_002,
        name="Defensa",
        position="defender",
        prices=[4_000_000, 5_000_000],
        points=[50, 70],
        averages=[5.0, 6.0],
        current_value=5_000_000,
    )

    response = client.get(
        f"/lineup-selection/members/{league_member.id}"
        "?position=goalkeeper"
        "&count=3"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["selected_count"] == 1
    assert result["selected_players"][0]["position"] == (
        "goalkeeper"
    )


def test_player_selector_excludes_injured_by_default(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=103_001,
        name="Delantero sano",
        position="forward",
        prices=[4_000_000, 5_000_000],
        points=[50, 70],
        averages=[5.0, 6.0],
        current_value=5_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=103_002,
        name="Delantero lesionado",
        position="forward",
        prices=[5_000_000, 6_000_000],
        points=[70, 100],
        averages=[7.0, 8.0],
        current_value=6_000_000,
        injured=True,
    )

    response = client.get(
        f"/lineup-selection/members/{league_member.id}"
        "?position=forward"
        "&count=2"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["exclude_injured"] is True
    assert result["selected_count"] == 1
    assert result["selected_players"][0]["player_name"] == (
        "Delantero sano"
    )


def test_player_selector_can_include_injured_players(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=104_001,
        name="Delantero sano",
        position="forward",
        prices=[4_000_000, 5_000_000],
        points=[50, 70],
        averages=[5.0, 6.0],
        current_value=5_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=104_002,
        name="Delantero lesionado",
        position="forward",
        prices=[5_000_000, 6_000_000],
        points=[70, 100],
        averages=[7.0, 8.0],
        current_value=6_000_000,
        injured=True,
    )

    response = client.get(
        f"/lineup-selection/members/{league_member.id}"
        "?position=forward"
        "&count=2"
        "&exclude_injured=false"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["exclude_injured"] is False
    assert result["selected_count"] == 2

    names = {
        player["player_name"]
        for player in result["selected_players"]
    }

    assert "Delantero lesionado" in names


def test_player_selector_rejects_invalid_count(client):
    response = client.get(
        "/lineup-selection/members/1"
        "?position=defender"
        "&count=0"
    )

    assert response.status_code == 404
