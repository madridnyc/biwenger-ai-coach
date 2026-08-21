from tests.helpers.league_factory import (
    add_test_squad_player,
    create_test_league_member,
)
from tests.lineup.test_formation_optimizer import (
    add_position_players,
)


def create_captain_test_squad(
    db_session,
    league_member,
):
    add_position_players(
        db_session,
        league_member=league_member,
        position="goalkeeper",
        count=1,
        starting_biwenger_id=150_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="defender",
        count=4,
        starting_biwenger_id=151_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="midfielder",
        count=4,
        starting_biwenger_id=152_000,
    )

    add_position_players(
        db_session,
        league_member=league_member,
        position="forward",
        count=2,
        starting_biwenger_id=153_000,
    )


def test_captain_selector_returns_404_for_missing_member(
    client,
):
    response = client.get(
        "/captain-selection/members/999"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Miembro de liga no encontrado."
    }


def test_captain_selector_selects_best_candidate(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_captain_test_squad(
        db_session,
        league_member,
    )

    best_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=154_001,
        name="Capitán excelente",
        position="forward",
        prices=[
            4_000_000,
            5_000_000,
            6_000_000,
            7_000_000,
            8_000_000,
        ],
        points=[
            80,
            105,
            130,
            155,
            180,
        ],
        averages=[
            7.0,
            7.5,
            8.0,
            8.5,
            9.0,
        ],
        current_value=8_000_000,
    )

    response = client.get(
        f"/captain-selection/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["captain"] is not None

    assert result["captain"]["squad_player_id"] == (
        best_player.id
    )

    assert result["captain"]["player_name"] == (
        "Capitán excelente"
    )

    assert 0.0 <= (
        result["captain"]["captain_score"]
    ) <= 100.0


def test_captain_selector_only_uses_starting_lineup(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_captain_test_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/captain-selection/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["candidates_count"] == 11
    assert result["captain"] is not None


def test_captain_selector_returns_ordered_alternatives(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_captain_test_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/captain-selection/members/{league_member.id}"
        "?alternatives_limit=3"
    )

    assert response.status_code == 200

    result = response.json()
    alternatives = result["alternatives"]

    assert len(alternatives) == 3

    scores = [
        alternative["captain_score"]
        for alternative in alternatives
    ]

    assert scores == sorted(
        scores,
        reverse=True,
    )

    assert all(
        alternative["player_id"]
        != result["captain"]["player_id"]
        for alternative in alternatives
    )


def test_captain_selector_respects_alternatives_limit(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_captain_test_squad(
        db_session,
        league_member,
    )

    response = client.get(
        f"/captain-selection/members/{league_member.id}"
        "?alternatives_limit=1"
    )

    assert response.status_code == 200

    result = response.json()

    assert len(result["alternatives"]) == 1


def test_captain_selector_returns_empty_when_no_formation(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=155_001,
        name="Único jugador",
        position="goalkeeper",
        prices=[
            3_000_000,
            3_500_000,
        ],
        points=[
            40,
            50,
        ],
        averages=[
            4.5,
            5.0,
        ],
        current_value=3_500_000,
    )

    response = client.get(
        f"/captain-selection/members/{league_member.id}"
    )

    assert response.status_code == 200

    assert response.json() == {
        "league_member_id": league_member.id,
        "formation": None,
        "candidates_count": 0,
        "captain": None,
        "alternatives": [],
    }


def test_captain_selector_excludes_injured_candidate(
    client,
    db_session,
):
    league_member = create_test_league_member(db_session)

    create_captain_test_squad(
        db_session,
        league_member,
    )

    injured_player = add_test_squad_player(
        db_session,
        league_member=league_member,
        biwenger_id=156_001,
        name="Capitán lesionado",
        position="forward",
        prices=[
            5_000_000,
            7_000_000,
            9_000_000,
        ],
        points=[
            100,
            140,
            180,
        ],
        averages=[
            8.0,
            8.5,
            9.0,
        ],
        current_value=9_000_000,
        injured=True,
    )

    response = client.get(
        f"/captain-selection/members/{league_member.id}"
    )

    assert response.status_code == 200

    result = response.json()

    selected_ids = {
        result["captain"]["squad_player_id"],
        *[
            alternative["squad_player_id"]
            for alternative in result["alternatives"]
        ],
    }

    assert injured_player.id not in selected_ids