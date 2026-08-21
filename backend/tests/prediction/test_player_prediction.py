from app.models.player import Player
from tests.helpers.player_factory import create_test_player


def test_prediction_returns_404_for_missing_player(client):
    response = client.get(
        "/predictions/players/999"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Jugador no encontrado."
    }


def test_prediction_without_snapshots(
    client,
    db_session,
):
    player = Player(
        biwenger_id=60_001,
        name="Jugador sin histórico",
        team="Equipo de prueba",
        team_id=None,
        position="midfielder",
        price=5_000_000,
        points=50,
        average_points=5.0,
        injured=False,
        status="ok",
    )

    db_session.add(player)
    db_session.commit()
    db_session.refresh(player)

    response = client.get(
        f"/predictions/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["snapshots_count"] == 0
    assert result["snapshots_used"] == 0
    assert result["current_price"] == 5_000_000
    assert result["predicted_price"] == 5_000_000
    assert result["price_direction"] == "unknown"
    assert result["confidence"] == 0.0


def test_prediction_estimates_rising_price(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=60_002,
        name="Jugador en subida",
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
    )

    response = client.get(
        f"/predictions/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["current_price"] == 5_000_000
    assert result["average_price_change"] == 500_000.0
    assert result["predicted_price"] == 5_500_000
    assert result["price_direction"] == "rising"

    assert result["current_points"] == 70
    assert result["predicted_points"] == 80
    assert result["average_points_change"] == 10.0

    assert 0.0 <= result["confidence"] <= 1.0


def test_prediction_estimates_falling_price(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=60_003,
        name="Jugador en caída",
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
    )

    response = client.get(
        f"/predictions/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["average_price_change"] == -1_000_000.0
    assert result["predicted_price"] == 5_000_000
    assert result["price_direction"] == "falling"
    assert result["predicted_points"] == 30


def test_prediction_uses_only_last_five_snapshots(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=60_004,
        name="Jugador con histórico largo",
        prices=[
            1_000_000,
            2_000_000,
            3_000_000,
            4_000_000,
            5_000_000,
            6_000_000,
            7_000_000,
        ],
        points=[
            10,
            20,
            30,
            40,
            50,
            60,
            70,
        ],
        averages=[
            1.0,
            2.0,
            3.0,
            4.0,
            5.0,
            6.0,
            7.0,
        ],
    )

    response = client.get(
        f"/predictions/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["snapshots_count"] == 7
    assert result["snapshots_used"] == 5
    assert result["current_price"] == 7_000_000
    assert result["predicted_price"] == 8_000_000