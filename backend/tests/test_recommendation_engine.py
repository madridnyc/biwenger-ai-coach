from tests.helpers.player_factory import create_test_player


def test_recommendation_returns_404_for_missing_player(client):
    response = client.get(
        "/recommendations/players/999"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Jugador no encontrado."
    }


def test_recommendation_returns_buy(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=7001,
        name="Jugador recomendado",
        prices=[
            4_000_000,
            4_500_000,
            5_000_000,
            5_500_000,
            6_000_000,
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

    response = client.get(
        f"/recommendations/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["player_id"] == player.id
    assert result["action"] == "buy"
    assert result["score"] >= 70
    assert len(result["reasons"]) == 7
    assert len(result["metrics"]) > 0


def test_recommendation_returns_sell(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=7002,
        name="Jugador para vender",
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

    response = client.get(
        f"/recommendations/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["action"] == "sell"
    assert result["score"] < 40
    assert len(result["reasons"]) == 7


def test_recommendation_returns_hold(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=7003,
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

    response = client.get(
        f"/recommendations/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["action"] == "hold"
    assert 40 <= result["score"] < 70


def test_recommendation_uses_player_score_engine(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=7004,
        name="Jugador score compartido",
        prices=[
            3_000_000,
            3_500_000,
            4_000_000,
        ],
        points=[
            40,
            55,
            70,
        ],
        averages=[
            5.0,
            6.0,
            7.0,
        ],
    )

    score_response = client.get(
        f"/scores/players/{player.id}"
    )

    recommendation_response = client.get(
        f"/recommendations/players/{player.id}"
    )

    assert score_response.status_code == 200
    assert recommendation_response.status_code == 200

    score_result = score_response.json()
    recommendation_result = recommendation_response.json()

    assert (
        recommendation_result["score"]
        == score_result["score"]
    )

    metrics = {
        metric["name"]: metric["value"]
        for metric in recommendation_result["metrics"]
    }

    assert metrics["grade"] == score_result["grade"]


def test_recommendation_confidence_is_between_zero_and_one(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=7005,
        name="Jugador confianza",
        prices=[
            3_000_000,
            3_500_000,
        ],
        points=[
            40,
            55,
        ],
        averages=[
            5.0,
            6.0,
        ],
    )

    response = client.get(
        f"/recommendations/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert 0.0 <= result["confidence"] <= 1.0
