from tests.helpers.league_factory import (
    add_test_market_player,
    add_test_squad_player,
    create_test_league_member,
)


def test_intelligence_returns_404_for_missing_member(client):
    response = client.get(
        "/intelligence/members/999"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Miembro de liga no encontrado."
    }


def test_intelligence_without_players(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=10_000_000,
    )

    response = client.get(
        f"/intelligence/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["league_member_id"] == league_member.id

    assert (
        result["squad_analysis"]["players_count"]
        == 0
    )

    assert (
        result["transfer_optimization"]
        ["recommendations"]
        == []
    )

    assert result["player_predictions"] == []

    assert result["summary"] == {
        "overall_rating": "E",
        "status": "critical",
        "confidence": 0.0,
        "players_analyzed": 0,
        "rising_players": 0,
        "falling_players": 0,
        "injured_players": 0,
        "recommended_transfers_count": 0,
    }


def test_intelligence_combines_squad_and_predictions(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=10_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=70_001,
        name="Jugador en subida",
        position="midfielder",
        prices=[
            4_000_000,
            4_500_000,
            5_000_000,
        ],
        points=[
            50,
            60,
            70,
        ],
        averages=[
            5.0,
            5.5,
            6.0,
        ],
        current_value=5_000_000,
        is_captain=True,
    )

    response = client.get(
        f"/intelligence/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert (
        result["squad_analysis"]["players_count"]
        == 1
    )

    assert len(result["player_predictions"]) == 1

    prediction = result["player_predictions"][0]

    assert prediction["player_name"] == (
        "Jugador en subida"
    )
    assert prediction["price_direction"] == "rising"
    assert prediction["predicted_price"] == 5_500_000

    assert result["summary"]["players_analyzed"] == 1
    assert result["summary"]["rising_players"] == 1
    assert result["summary"]["falling_players"] == 0


def test_intelligence_includes_transfer_recommendations(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=10_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=71_001,
        name="Jugador débil",
        position="forward",
        prices=[
            8_000_000,
            6_000_000,
            4_000_000,
        ],
        points=[
            25,
            18,
            10,
        ],
        averages=[
            3.0,
            2.2,
            1.5,
        ],
        current_value=4_000_000,
        sell_price=4_000_000,
    )

    add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=71_002,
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
        external_id=71_100,
    )

    response = client.get(
        f"/intelligence/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    recommendations = (
        result["transfer_optimization"]
        ["recommendations"]
    )

    assert len(recommendations) == 1
    assert recommendations[0]["decision"] == "accept"
    assert recommendations[0]["score_change"] > 0

    assert (
        result["summary"]
        ["recommended_transfers_count"]
        == 1
    )


def test_intelligence_detects_injured_and_falling_player(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=72_001,
        name="Jugador lesionado",
        position="defender",
        prices=[
            8_000_000,
            7_000_000,
            6_000_000,
        ],
        points=[
            60,
            50,
            40,
        ],
        averages=[
            6.0,
            5.0,
            4.0,
        ],
        current_value=6_000_000,
        injured=True,
    )

    response = client.get(
        f"/intelligence/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["summary"]["falling_players"] == 1
    assert result["summary"]["injured_players"] == 1