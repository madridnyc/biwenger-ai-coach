def create_competition(client) -> int:
    response = client.post(
        "/competitions/",
        json={
            "name": "LaLiga EA Sports",
            "country": "España",
            "season": "2026/2027",
        },
    )

    assert response.status_code == 200
    return response.json()["id"]


def test_create_and_list_team(client):
    competition_id = create_competition(client)

    create_response = client.post(
        "/teams/",
        json={
            "external_id": 101,
            "name": "Rayo Vallecano",
            "short_name": "RAY",
            "country": "España",
            "logo_url": None,
            "competition_id": competition_id,
        },
    )

    assert create_response.status_code == 201

    created = create_response.json()

    assert created["id"] == 1
    assert created["external_id"] == 101
    assert created["name"] == "Rayo Vallecano"
    assert created["short_name"] == "RAY"
    assert created["competition_id"] == competition_id

    list_response = client.get("/teams/")

    assert list_response.status_code == 200

    teams = list_response.json()

    assert len(teams) == 1
    assert teams[0]["name"] == "Rayo Vallecano"


def test_get_team(client):
    competition_id = create_competition(client)

    create_response = client.post(
        "/teams/",
        json={
            "name": "Real Madrid",
            "short_name": "RMA",
            "competition_id": competition_id,
        },
    )

    team_id = create_response.json()["id"]

    response = client.get(f"/teams/{team_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Real Madrid"


def test_update_team(client):
    competition_id = create_competition(client)

    create_response = client.post(
        "/teams/",
        json={
            "name": "FC Barcelona",
            "short_name": "BAR",
            "competition_id": competition_id,
        },
    )

    team_id = create_response.json()["id"]

    update_response = client.put(
        f"/teams/{team_id}",
        json={
            "name": "Barcelona",
            "short_name": "FCB",
        },
    )

    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Barcelona"
    assert update_response.json()["short_name"] == "FCB"


def test_delete_team(client):
    competition_id = create_competition(client)

    create_response = client.post(
        "/teams/",
        json={
            "name": "Atlético de Madrid",
            "short_name": "ATM",
            "competition_id": competition_id,
        },
    )

    team_id = create_response.json()["id"]

    delete_response = client.delete(f"/teams/{team_id}")

    assert delete_response.status_code == 200
    assert delete_response.json() == {"deleted": True}

    get_response = client.get(f"/teams/{team_id}")

    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Team not found"


def test_create_team_with_missing_competition(client):
    response = client.post(
        "/teams/",
        json={
            "name": "Equipo inexistente",
            "competition_id": 999,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Competition not found"


def test_duplicate_external_id_returns_409(client):
    competition_id = create_competition(client)

    payload = {
        "external_id": 500,
        "name": "Primer equipo",
        "competition_id": competition_id,
    }

    first_response = client.post("/teams/", json=payload)

    assert first_response.status_code == 201

    second_response = client.post(
        "/teams/",
        json={
            "external_id": 500,
            "name": "Segundo equipo",
            "competition_id": competition_id,
        },
    )

    assert second_response.status_code == 409