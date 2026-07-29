def test_mock_sync_creates_domain_data(client):
    response = client.post("/sync/mock")

    assert response.status_code == 200

    result = response.json()

    assert result["competitions_created"] == 1
    assert result["teams_created"] == 2
    assert result["players_created"] == 4

    competitions_response = client.get("/competitions/")
    teams_response = client.get("/teams/")
    players_response = client.get("/players/")

    assert competitions_response.status_code == 200
    assert teams_response.status_code == 200
    assert players_response.status_code == 200

    assert len(competitions_response.json()) == 1
    assert len(teams_response.json()) == 2
    assert len(players_response.json()) == 4


def test_mock_sync_is_idempotent(client):
    first_response = client.post("/sync/mock")
    second_response = client.post("/sync/mock")

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    result = second_response.json()

    assert result["competitions_created"] == 0
    assert result["competitions_updated"] == 1
    assert result["teams_created"] == 0
    assert result["teams_updated"] == 2
    assert result["players_created"] == 0
    assert result["players_updated"] == 4


def test_mock_sync_creates_players_with_team_data(client):
    response = client.post("/sync/mock")

    assert response.status_code == 200

    players_response = client.get("/players/")

    assert players_response.status_code == 200

    players = players_response.json()

    assert len(players) == 4

    team_names = {player["team"] for player in players}

    assert "Rayo Vallecano" in team_names
    assert "Real Madrid" in team_names