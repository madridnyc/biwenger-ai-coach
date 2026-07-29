def test_create_and_list_competition(client):
    create_response = client.post(
        "/competitions/",
        json={
            "name": "LaLiga EA Sports",
            "country": "España",
            "season": "2026/2027",
        },
    )

    assert create_response.status_code == 200

    created = create_response.json()

    assert created["id"] == 1
    assert created["name"] == "LaLiga EA Sports"
    assert created["country"] == "España"
    assert created["season"] == "2026/2027"

    list_response = client.get("/competitions/")

    assert list_response.status_code == 200

    competitions = list_response.json()

    assert len(competitions) == 1
    assert competitions[0]["name"] == "LaLiga EA Sports"


def test_get_missing_competition_returns_404(client):
    response = client.get("/competitions/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Competition not found"


def test_delete_competition(client):
    create_response = client.post(
        "/competitions/",
        json={
            "name": "Premier League",
            "country": "Inglaterra",
            "season": "2026/2027",
        },
    )

    competition_id = create_response.json()["id"]

    delete_response = client.delete(
        f"/competitions/{competition_id}"
    )

    assert delete_response.status_code == 200
    assert delete_response.json() == {"deleted": True}

    get_response = client.get(
        f"/competitions/{competition_id}"
    )

    assert get_response.status_code == 404