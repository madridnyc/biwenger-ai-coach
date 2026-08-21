from app.models.player import Player
from app.models.player_snapshot import PlayerSnapshot
from app.models.sync_run import SyncRun


def test_player_analytics_returns_404_for_missing_player(client):
    response = client.get("/analytics/players/999")

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Jugador no encontrado."
    }


def test_player_analytics_without_snapshots(
    client,
    db_session,
):
    player = Player(
        biwenger_id=5001,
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
        f"/analytics/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["player_id"] == player.id
    assert result["current_price"] == 5_000_000
    assert result["previous_price"] is None
    assert result["price_change"] is None
    assert result["price_change_percentage"] is None

    assert result["highest_price"] == 5_000_000
    assert result["lowest_price"] == 5_000_000
    assert result["price_change_total"] is None
    assert result["price_change_total_percentage"] is None

    assert result["points_per_million"] == 10.0
    assert result["trend"] == "unknown"
    assert result["snapshots_count"] == 0


def test_player_analytics_with_two_snapshots(
    client,
    db_session,
):
    player = Player(
        biwenger_id=5002,
        name="Jugador en subida",
        team="Equipo de prueba",
        team_id=None,
        position="forward",
        price=6_000_000,
        points=90,
        average_points=6.0,
        injured=False,
        status="ok",
    )

    db_session.add(player)
    db_session.flush()

    first_sync = SyncRun(
        provider="mock",
        status="completed",
    )

    second_sync = SyncRun(
        provider="mock",
        status="completed",
    )

    db_session.add_all([
        first_sync,
        second_sync,
    ])
    db_session.flush()

    first_snapshot = PlayerSnapshot(
        sync_run_id=first_sync.id,
        player_id=player.id,
        team_id=None,
        price=5_000_000,
        points=70,
        average_points=5.5,
        injured=False,
        status="ok",
    )

    second_snapshot = PlayerSnapshot(
        sync_run_id=second_sync.id,
        player_id=player.id,
        team_id=None,
        price=6_000_000,
        points=90,
        average_points=6.0,
        injured=False,
        status="ok",
    )

    db_session.add_all([
        first_snapshot,
        second_snapshot,
    ])
    db_session.commit()

    response = client.get(
        f"/analytics/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["current_price"] == 6_000_000
    assert result["previous_price"] == 5_000_000
    assert result["price_change"] == 1_000_000
    assert result["price_change_percentage"] == 20.0

    assert result["highest_price"] == 6_000_000
    assert result["lowest_price"] == 5_000_000
    assert result["price_change_total"] == 1_000_000
    assert result["price_change_total_percentage"] == 20.0

    assert result["points_per_million"] == 15.0
    assert result["trend"] == "rising"
    assert result["snapshots_count"] == 2


def test_player_analytics_uses_full_price_history(
    client,
    db_session,
):
    player = Player(
        biwenger_id=5003,
        name="Jugador con histórico",
        team="Equipo de prueba",
        team_id=None,
        position="midfielder",
        price=7_000_000,
        points=100,
        average_points=6.5,
        injured=False,
        status="ok",
    )

    db_session.add(player)
    db_session.flush()

    sync_runs = [
        SyncRun(
            provider="mock",
            status="completed",
        )
        for _ in range(4)
    ]

    db_session.add_all(sync_runs)
    db_session.flush()

    prices = [
        5_000_000,
        7_500_000,
        4_500_000,
        7_000_000,
    ]

    points = [
        60,
        75,
        85,
        100,
    ]

    snapshots = []

    for index, sync_run in enumerate(sync_runs):
        snapshots.append(
            PlayerSnapshot(
                sync_run_id=sync_run.id,
                player_id=player.id,
                team_id=None,
                price=prices[index],
                points=points[index],
                average_points=5.0 + index * 0.5,
                injured=False,
                status="ok",
            )
        )

    db_session.add_all(snapshots)
    db_session.commit()

    response = client.get(
        f"/analytics/players/{player.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["current_price"] == 7_000_000
    assert result["previous_price"] == 4_500_000
    assert result["price_change"] == 2_500_000
    assert result["price_change_percentage"] == 55.56

    assert result["highest_price"] == 7_500_000
    assert result["lowest_price"] == 4_500_000
    assert result["price_change_total"] == 2_000_000
    assert result["price_change_total_percentage"] == 40.0

    assert result["trend"] == "rising"
    assert result["snapshots_count"] == 4