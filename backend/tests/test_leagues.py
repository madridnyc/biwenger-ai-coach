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


def test_create_and_list_league(client):
    competition_id = create_competition(client)

    create_response = client.post(
        "/leagues/",
        json={
            "name": "Liga Amigos",
            "competition_id": competition_id,
        },
    )

    assert create_response.status_code == 201

    created = create_response.json()

    assert created["id"] == 1
    assert created["name"] == "Liga Amigos"
    assert created["competition_id"] == competition_id

    list_response = client.get("/leagues/")

    assert list_response.status_code == 200

    leagues = list_response.json()

    assert len(leagues) == 1
    assert leagues[0]["name"] == "Liga Amigos"


def test_update_league(client):
    competition_id = create_competition(client)

    create_response = client.post(
        "/leagues/",
        json={
            "name": "Liga inicial",
            "competition_id": competition_id,
        },
    )

    league_id = create_response.json()["id"]

    update_response = client.put(
        f"/leagues/{league_id}",
        json={
            "name": "Liga Amigos Vallecas",
        },
    )

    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Liga Amigos Vallecas"


def test_delete_league(client):
    competition_id = create_competition(client)

    create_response = client.post(
        "/leagues/",
        json={
            "name": "Liga temporal",
            "competition_id": competition_id,
        },
    )

    league_id = create_response.json()["id"]

    delete_response = client.delete(
        f"/leagues/{league_id}"
    )

    assert delete_response.status_code == 200
    assert delete_response.json() == {"deleted": True}

    get_response = client.get(f"/leagues/{league_id}")

    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Liga no encontrada."
