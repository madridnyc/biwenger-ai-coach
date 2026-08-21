from tests.helpers.league_factory import (
    add_test_market_player,
    add_test_squad_player,
    create_test_league_member,
)


def test_transfer_optimizer_returns_404_for_missing_member(client):
    response = client.get(
        "/transfer-optimizations/members/999"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Miembro de liga no encontrado."
    }


def test_transfer_optimizer_returns_best_operations(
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
        biwenger_id=31_001,
        name="Centrocampista débil",
        position="midfielder",
        prices=[
            8_000_000,
            6_000_000,
            5_000_000,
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
        current_value=5_000_000,
        sell_price=5_000_000,
    )

    add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=31_002,
        name="Centrocampista bueno",
        position="midfielder",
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
        asking_price=7_000_000,
        external_id=51_001,
    )

    add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=31_003,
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
        asking_price=6_000_000,
        external_id=51_002,
    )

    response = client.get(
        f"/transfer-optimizations/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["combinations_evaluated"] == 2
    assert result["viable_combinations"] >= 1
    assert len(result["recommendations"]) >= 1

    first = result["recommendations"][0]

    assert first["financially_viable"] is True
    assert first["score_change"] > 0

    if len(result["recommendations"]) >= 2:
        assert (
            result["recommendations"][0]["score_change"]
            >= result["recommendations"][1]["score_change"]
        )


def test_transfer_optimizer_respects_limit(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=20_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=32_001,
        name="Jugador plantilla",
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
    )

    for index in range(3):
        add_test_market_player(
            db_session,
            league_member=league_member,
            biwenger_id=32_100 + index,
            name=f"Delantero mercado {index}",
            position="forward",
            prices=[
                3_000_000,
                4_000_000,
                5_000_000 + index * 100_000,
            ],
            points=[
                60,
                80,
                100 + index * 5,
            ],
            averages=[
                6.0,
                7.0,
                8.0,
            ],
            asking_price=6_000_000 + index * 100_000,
            external_id=52_100 + index,
        )

    response = client.get(
        f"/transfer-optimizations/members/{league_member.id}"
        "?limit=2"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["limit"] == 2
    assert len(result["recommendations"]) <= 2


def test_transfer_optimizer_filters_different_positions(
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
        biwenger_id=33_001,
        name="Defensa plantilla",
        position="defender",
        prices=[
            6_000_000,
            5_000_000,
        ],
        points=[
            30,
            20,
        ],
        averages=[
            4.0,
            3.0,
        ],
        current_value=5_000_000,
    )

    add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=33_002,
        name="Delantero mercado",
        position="forward",
        prices=[
            4_000_000,
            5_000_000,
        ],
        points=[
            70,
            100,
        ],
        averages=[
            7.0,
            8.0,
        ],
        asking_price=6_000_000,
        external_id=53_001,
    )

    response = client.get(
        f"/transfer-optimizations/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["same_position_only"] is True
    assert result["combinations_evaluated"] == 0
    assert result["recommendations"] == []

    response_without_filter = client.get(
        f"/transfer-optimizations/members/{league_member.id}"
        "?same_position_only=false"
    )

    assert response_without_filter.status_code == 200

    result_without_filter = response_without_filter.json()

    assert result_without_filter["combinations_evaluated"] == 1


def test_transfer_optimizer_excludes_unaffordable_operations(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=0,
    )

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=34_001,
        name="Jugador barato",
        position="goalkeeper",
        prices=[
            1_000_000,
            1_000_000,
        ],
        points=[
            20,
            20,
        ],
        averages=[
            3.0,
            3.0,
        ],
        current_value=1_000_000,
        sell_price=1_000_000,
    )

    add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=34_002,
        name="Portero caro",
        position="goalkeeper",
        prices=[
            8_000_000,
            9_000_000,
        ],
        points=[
            80,
            100,
        ],
        averages=[
            7.0,
            8.0,
        ],
        asking_price=10_000_000,
        external_id=54_001,
    )

    response = client.get(
        f"/transfer-optimizations/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["combinations_evaluated"] == 1
    assert result["viable_combinations"] == 0
    assert result["recommendations"] == []


def test_transfer_optimizer_without_squad_or_market(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    response = client.get(
        f"/transfer-optimizations/members/{league_member.id}"
    )

    assert response.status_code == 200

    assert response.json() == {
        "league_member_id": league_member.id,
        "combinations_evaluated": 0,
        "viable_combinations": 0,
        "limit": 10,
        "same_position_only": True,
        "recommendations": [],
    }