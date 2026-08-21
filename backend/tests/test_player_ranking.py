from tests.helpers.player_factory import create_test_player


def create_ranking_players(db_session):
    excellent_player = create_test_player(
        db_session,
        biwenger_id=9001,
        name="Jugador excelente",
        prices=[
            3_000_000,
            3_500_000,
            4_000_000,
            4_500_000,
            5_000_000,
        ],
        points=[
            70,
            85,
            100,
            115,
            130,
        ],
        averages=[
            6.5,
            7.0,
            7.5,
            8.0,
            8.5,
        ],
    )

    stable_player = create_test_player(
        db_session,
        biwenger_id=9002,
        name="Jugador estable",
        prices=[
            5_000_000,
            5_000_000,
        ],
        points=[
            25,
            25,
        ],
        averages=[
            4.0,
            4.0,
        ],
    )

    falling_player = create_test_player(
        db_session,
        biwenger_id=9003,
        name="Jugador en caída",
        prices=[
            10_000_000,
            8_000_000,
            6_000_000,
        ],
        points=[
            20,
            15,
            10,
        ],
        averages=[
            2.8,
            2.2,
            1.5,
        ],
    )

    return (
        excellent_player,
        stable_player,
        falling_player,
    )


def test_player_ranking_returns_players_ordered_by_score(
    client,
    db_session,
):
    create_ranking_players(db_session)

    response = client.get("/rankings/players")

    assert response.status_code == 200

    result = response.json()
    players = result["players"]

    assert result["total"] == 3
    assert result["limit"] == 10
    assert result["action_filter"] is None
    assert len(players) == 3

    assert players[0]["position"] == 1
    assert players[1]["position"] == 2
    assert players[2]["position"] == 3

    assert players[0]["score"] >= players[1]["score"]
    assert players[1]["score"] >= players[2]["score"]

    assert players[0]["player_name"] == "Jugador excelente"
    assert players[-1]["player_name"] == "Jugador en caída"


def test_player_ranking_respects_limit(
    client,
    db_session,
):
    create_ranking_players(db_session)

    response = client.get(
        "/rankings/players?limit=2"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total"] == 3
    assert result["limit"] == 2
    assert len(result["players"]) == 2

    assert result["players"][0]["position"] == 1
    assert result["players"][1]["position"] == 2


def test_player_ranking_filters_buy_players(
    client,
    db_session,
):
    excellent_player, _, _ = create_ranking_players(
        db_session
    )

    response = client.get(
        "/rankings/players?action=buy"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["action_filter"] == "buy"
    assert result["total"] >= 1

    player_ids = {
        player["player_id"]
        for player in result["players"]
    }

    assert excellent_player.id in player_ids

    for player in result["players"]:
        assert player["action"] == "buy"
        assert player["score"] >= 70


def test_player_ranking_filters_hold_players(
    client,
    db_session,
):
    _, stable_player, _ = create_ranking_players(
        db_session
    )

    response = client.get(
        "/rankings/players?action=hold"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["action_filter"] == "hold"
    assert result["total"] >= 1

    player_ids = {
        player["player_id"]
        for player in result["players"]
    }

    assert stable_player.id in player_ids

    for player in result["players"]:
        assert player["action"] == "hold"
        assert 40 <= player["score"] < 70


def test_player_ranking_filters_sell_players(
    client,
    db_session,
):
    _, _, falling_player = create_ranking_players(
        db_session
    )

    response = client.get(
        "/rankings/players?action=sell"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["action_filter"] == "sell"
    assert result["total"] >= 1

    player_ids = {
        player["player_id"]
        for player in result["players"]
    }

    assert falling_player.id in player_ids

    for player in result["players"]:
        assert player["action"] == "sell"
        assert player["score"] < 40


def test_player_ranking_rejects_invalid_action(client):
    response = client.get(
        "/rankings/players?action=invalid"
    )

    assert response.status_code == 422


def test_player_ranking_rejects_invalid_limit(client):
    response = client.get(
        "/rankings/players?limit=0"
    )

    assert response.status_code == 422

    response = client.get(
        "/rankings/players?limit=101"
    )

    assert response.status_code == 422


def test_player_ranking_without_players_returns_empty_list(
    client,
):
    response = client.get("/rankings/players")

    assert response.status_code == 200

    assert response.json() == {
        "total": 0,
        "limit": 10,
        "action_filter": None,
        "players": [],
    }