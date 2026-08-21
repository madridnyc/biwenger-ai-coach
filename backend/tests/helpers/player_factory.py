from app.models.player import Player
from app.models.player_snapshot import PlayerSnapshot
from app.models.sync_run import SyncRun


def create_test_player(
    db_session,
    *,
    biwenger_id: int,
    name: str,
    prices: list[int],
    points: list[int],
    averages: list[float],
    team: str = "Equipo de prueba",
    position: str = "midfielder",
):
    player = Player(
        biwenger_id=biwenger_id,
        name=name,
        team=team,
        team_id=None,
        position=position,
        price=prices[-1],
        points=points[-1],
        average_points=averages[-1],
        injured=False,
        status="ok",
    )

    db_session.add(player)
    db_session.flush()

    sync_runs = []

    for _ in prices:
        sync_runs.append(
            SyncRun(
                provider="mock",
                status="completed",
            )
        )

    db_session.add_all(sync_runs)
    db_session.flush()

    snapshots = []

    for index, sync_run in enumerate(sync_runs):
        snapshots.append(
            PlayerSnapshot(
                sync_run_id=sync_run.id,
                player_id=player.id,
                team_id=None,
                price=prices[index],
                points=points[index],
                average_points=averages[index],
                injured=False,
                status="ok",
            )
        )

    db_session.add_all(snapshots)

    db_session.commit()
    db_session.refresh(player)

    return player