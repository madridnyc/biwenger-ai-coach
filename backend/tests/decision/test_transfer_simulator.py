from app.services.decision.transfer_simulator import (
    TransferSimulator,
)
from tests.helpers.league_factory import (
    add_test_market_player,
    add_test_squad_player,
    create_test_league_member,
)


def test_transfer_simulation_returns_404_for_missing_data(client):
    response = client.get(
        "/transfer-simulations"
        "?league_member_id=999"
        "&squad_player_id=999"
        "&market_player_id=999"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": (
            "No se pudo encontrar el miembro, "
            "el jugador de plantilla o el jugador de mercado."
        )
    }


def test_transfer_simulation_accepts_score_improvement(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=5_000_000,
    )

    squad_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=21_001,
        name="Jugador vendido",
        position="midfielder",
        prices=[
            7_000_000,
            6_000_000,
            5_000_000,
        ],
        points=[
            30,
            20,
            10,
        ],
        averages=[
            3.0,
            2.5,
            1.5,
        ],
        current_value=5_000_000,
        sell_price=5_500_000,
    )

    market_player = add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=21_002,
        name="Jugador comprado",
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
        asking_price=8_000_000,
        external_id=41_001,
    )

    response = client.get(
        "/transfer-simulations"
        f"?league_member_id={league_member.id}"
        f"&squad_player_id={squad_player.id}"
        f"&market_player_id={market_player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["decision"] == "accept"
    assert result["financially_viable"] is True
    assert result["same_position"] is True

    assert result["current_balance"] == 5_000_000
    assert result["sale_price"] == 5_500_000
    assert result["purchase_price"] == 8_000_000
    assert result["balance_after_transfer"] == 2_500_000

    assert result["score_change"] > 0

    assert (
        result["purchased_player"]["score"]
        > result["sold_player"]["score"]
    )


def test_transfer_simulation_rejects_negative_balance(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=1_000_000,
    )

    squad_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=22_001,
        name="Jugador barato",
        position="defender",
        prices=[
            2_000_000,
            2_000_000,
        ],
        points=[
            30,
            35,
        ],
        averages=[
            4.0,
            4.5,
        ],
        current_value=2_000_000,
        sell_price=2_000_000,
    )

    market_player = add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=22_002,
        name="Jugador caro",
        position="defender",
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
        external_id=42_001,
    )

    response = client.get(
        "/transfer-simulations"
        f"?league_member_id={league_member.id}"
        f"&squad_player_id={squad_player.id}"
        f"&market_player_id={market_player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["decision"] == "reject"
    assert result["financially_viable"] is False
    assert result["balance_after_transfer"] == -7_000_000

    assert (
        "La operación dejaría el presupuesto en negativo."
        in result["reasons"]
    )


def test_transfer_simulation_rejects_score_reduction(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=10_000_000,
    )

    squad_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=23_001,
        name="Jugador fuerte",
        position="forward",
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
        sell_price=6_000_000,
    )

    market_player = add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=23_002,
        name="Jugador débil",
        position="forward",
        prices=[
            6_000_000,
            5_000_000,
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
        asking_price=4_000_000,
        external_id=43_001,
    )

    response = client.get(
        "/transfer-simulations"
        f"?league_member_id={league_member.id}"
        f"&squad_player_id={squad_player.id}"
        f"&market_player_id={market_player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["financially_viable"] is True
    assert result["decision"] == "reject"
    assert result["score_change"] < 0

    assert (
        "La puntuación media de la plantilla empeora."
        in result["reasons"]
    )


def test_transfer_simulation_detects_different_positions(
    client,
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        balance=10_000_000,
    )

    squad_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=24_001,
        name="Defensa vendido",
        position="defender",
        prices=[
            5_000_000,
            5_000_000,
        ],
        points=[
            30,
            30,
        ],
        averages=[
            4.0,
            4.0,
        ],
        current_value=5_000_000,
    )

    market_player = add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=24_002,
        name="Delantero comprado",
        position="forward",
        prices=[
            4_000_000,
            5_000_000,
        ],
        points=[
            60,
            80,
        ],
        averages=[
            6.0,
            7.0,
        ],
        asking_price=6_000_000,
        external_id=44_001,
    )

    response = client.get(
        "/transfer-simulations"
        f"?league_member_id={league_member.id}"
        f"&squad_player_id={squad_player.id}"
        f"&market_player_id={market_player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["same_position"] is False

    assert (
        "Los jugadores ocupan posiciones diferentes."
        in result["reasons"]
    )


def test_transfer_simulation_rejects_inactive_market_player(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    squad_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=25_001,
        name="Jugador plantilla",
        position="midfielder",
        prices=[
            5_000_000,
            5_500_000,
        ],
        points=[
            50,
            60,
        ],
        averages=[
            5.0,
            5.5,
        ],
        current_value=5_500_000,
    )

    market_player = add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=25_002,
        name="Jugador inactivo",
        position="midfielder",
        prices=[
            4_000_000,
            4_500_000,
        ],
        points=[
            50,
            60,
        ],
        averages=[
            5.0,
            5.5,
        ],
        asking_price=5_000_000,
        external_id=45_001,
        status="expired",
    )

    response = client.get(
        "/transfer-simulations"
        f"?league_member_id={league_member.id}"
        f"&squad_player_id={squad_player.id}"
        f"&market_player_id={market_player.id}"
    )

    assert response.status_code == 404


def test_transfer_simulator_reuses_cached_player_scores(
    db_session,
    monkeypatch,
):
    league_member = create_test_league_member(
        db_session,
        balance=10_000_000,
    )

    squad_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=26_001,
        name="Jugador plantilla caché",
        position="midfielder",
        prices=[
            5_000_000,
            5_500_000,
        ],
        points=[
            50,
            60,
        ],
        averages=[
            5.0,
            5.5,
        ],
        current_value=5_500_000,
    )

    market_player = add_test_market_player(
        db_session,
        league_member=league_member,
        biwenger_id=26_002,
        name="Jugador mercado caché",
        position="midfielder",
        prices=[
            4_000_000,
            5_000_000,
        ],
        points=[
            60,
            80,
        ],
        averages=[
            6.0,
            7.0,
        ],
        asking_price=6_000_000,
        external_id=46_001,
    )

    simulator = TransferSimulator()

    original_method = (
        simulator.score_service.get_player_score
    )

    calls = 0

    def counting_method(*args, **kwargs):
        nonlocal calls

        calls += 1

        return original_method(*args, **kwargs)

    monkeypatch.setattr(
        simulator.score_service,
        "get_player_score",
        counting_method,
    )

    first_result = simulator.simulate(
        db_session,
        league_member_id=league_member.id,
        squad_player_id=squad_player.id,
        market_player_id=market_player.id,
    )

    calls_after_first_simulation = calls

    second_result = simulator.simulate(
        db_session,
        league_member_id=league_member.id,
        squad_player_id=squad_player.id,
        market_player_id=market_player.id,
    )

    assert first_result is not None
    assert second_result is not None

    assert calls_after_first_simulation == 2
    assert calls == calls_after_first_simulation


def test_transfer_simulator_clear_cache():
    simulator = TransferSimulator()

    simulator._score_cache[999] = object()

    simulator.clear_cache()

    assert simulator._score_cache == {}