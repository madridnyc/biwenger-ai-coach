import pytest

from app.core.exceptions import InvalidScoreWeightsError
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)
from app.services.scoring.weights import ScoreWeights
from tests.helpers.player_factory import create_test_player


def test_player_score_returns_404_for_missing_player(client):
    response = client.get("/scores/players/999")

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Jugador no encontrado."
    }


def test_player_score_returns_high_score(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=8001,
        name="Jugador excelente",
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
        f"/scores/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["player_id"] == player.id
    assert result["score"] >= 70
    assert result["grade"] in {"A+", "A", "B"}
    assert len(result["components"]) == 7
    assert {
        component["name"]
        for component in result["components"]
    } >= {
        "starting_probability",
        "expected_minutes",
    }


def test_player_score_returns_low_score(
    client,
    db_session,
):
    player = create_test_player(
        db_session,
        biwenger_id=8002,
        name="Jugador en caída",
        prices=[
            10_000_000,
            8_000_000,
            6_000_000,
        ],
        points=[
            30,
            25,
            20,
        ],
        averages=[
            3.0,
            2.5,
            2.0,
        ],
    )

    response = client.get(
        f"/scores/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["score"] < 50
    assert result["grade"] == "E"


def test_player_score_weights_must_total_100():
    invalid_weights = ScoreWeights(
        form=20,
        profitability=20,
        trend=20,
        market_value=20,
        history=10,
    )

    with pytest.raises(
        InvalidScoreWeightsError
    ) as error:
        PlayerScoreService(
            weights=invalid_weights
        )

    assert str(error.value) == (
        "La suma de los pesos del score debe ser 100."
    )
