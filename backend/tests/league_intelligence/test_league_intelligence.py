from app.core.security import hash_password
from app.models.competition import Competition
from app.models.league import League
from app.models.league_member import LeagueMember
from app.models.user import User
from tests.helpers.league_factory import add_test_squad_player


def create_test_league(
    db_session,
) -> League:
    competition = Competition(
        name="Competición inteligencia",
        country="España",
        season="2026/2027",
    )

    db_session.add(competition)
    db_session.flush()

    league = League(
        external_id=90_001,
        name="Liga inteligente",
        competition_id=competition.id,
        current_matchday=5,
    )

    db_session.add(league)
    db_session.commit()
    db_session.refresh(league)

    return league


def add_member_to_league(
    db_session,
    *,
    league: League,
    suffix: int,
    username: str,
    team_name: str,
    balance: int,
    total_points: int,
    ranking_position: int,
) -> LeagueMember:
    user = User(
        external_id=91_000 + suffix,
        username=username,
        email=f"{username}@example.com",
        hashed_password=hash_password("Password123!"),
        is_active=True,
        is_superuser=False,
    )

    db_session.add(user)
    db_session.flush()

    member = LeagueMember(
        external_id=92_000 + suffix,
        league_id=league.id,
        user_id=user.id,
        team_name=team_name,
        balance=balance,
        total_points=total_points,
        ranking_position=ranking_position,
    )

    db_session.add(member)
    db_session.commit()
    db_session.refresh(member)

    return member


def test_league_intelligence_returns_404_for_missing_league(
    client,
):
    response = client.get(
        "/league-intelligence/leagues/999"
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Liga no encontrada."
    }


def test_league_intelligence_without_members(
    client,
    db_session,
):
    league = create_test_league(db_session)

    response = client.get(
        f"/league-intelligence/leagues/{league.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["league_id"] == league.id
    assert result["league_name"] == "Liga inteligente"
    assert result["current_matchday"] == 5

    assert result["summary"] == {
        "members_count": 0,
        "players_count": 0,
        "total_squad_value": 0,
        "total_balances": 0,
        "total_wealth": 0,
        "average_squad_score": 0.0,
        "injured_players_count": 0,
    }

    assert result["best_squad"] is None
    assert result["weakest_squad"] is None
    assert result["richest_manager"] is None
    assert result["highest_wealth_manager"] is None
    assert result["strategic_ranking"] == []


def test_league_intelligence_orders_members_by_squad_score(
    client,
    db_session,
):
    league = create_test_league(db_session)

    strong_member = add_member_to_league(
        db_session,
        league=league,
        suffix=1,
        username="manager_fuerte",
        team_name="Equipo fuerte",
        balance=5_000_000,
        total_points=200,
        ranking_position=1,
    )

    weak_member = add_member_to_league(
        db_session,
        league=league,
        suffix=2,
        username="manager_debil",
        team_name="Equipo débil",
        balance=10_000_000,
        total_points=100,
        ranking_position=2,
    )

    add_test_squad_player(
        db_session,
        league_member=strong_member,
        biwenger_id=93_001,
        name="Jugador excelente",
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
    )

    add_test_squad_player(
        db_session,
        league_member=weak_member,
        biwenger_id=93_002,
        name="Jugador débil",
        position="forward",
        prices=[
            8_000_000,
            6_000_000,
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
        current_value=4_000_000,
    )

    response = client.get(
        f"/league-intelligence/leagues/{league.id}"
    )

    assert response.status_code == 200

    result = response.json()
    ranking = result["strategic_ranking"]

    assert len(ranking) == 2

    assert ranking[0]["position"] == 1
    assert ranking[0]["team_name"] == "Equipo fuerte"

    assert ranking[1]["position"] == 2
    assert ranking[1]["team_name"] == "Equipo débil"

    assert ranking[0]["overall_score"] > (
        ranking[1]["overall_score"]
    )

    assert result["best_squad"]["team_name"] == (
        "Equipo fuerte"
    )

    assert result["weakest_squad"]["team_name"] == (
        "Equipo débil"
    )


def test_league_intelligence_detects_richest_manager(
    client,
    db_session,
):
    league = create_test_league(db_session)

    rich_member = add_member_to_league(
        db_session,
        league=league,
        suffix=1,
        username="manager_rico",
        team_name="Equipo rico",
        balance=20_000_000,
        total_points=100,
        ranking_position=2,
    )

    poor_member = add_member_to_league(
        db_session,
        league=league,
        suffix=2,
        username="manager_pobre",
        team_name="Equipo pobre",
        balance=2_000_000,
        total_points=200,
        ranking_position=1,
    )

    add_test_squad_player(
        db_session,
        league_member=rich_member,
        biwenger_id=94_001,
        name="Jugador rico",
        position="midfielder",
        prices=[
            4_000_000,
            4_500_000,
        ],
        points=[
            40,
            50,
        ],
        averages=[
            4.5,
            5.0,
        ],
        current_value=5_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=poor_member,
        biwenger_id=94_002,
        name="Jugador pobre",
        position="midfielder",
        prices=[
            6_000_000,
            7_000_000,
        ],
        points=[
            70,
            90,
        ],
        averages=[
            6.5,
            7.5,
        ],
        current_value=7_000_000,
    )

    response = client.get(
        f"/league-intelligence/leagues/{league.id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["richest_manager"]["team_name"] == (
        "Equipo rico"
    )
    assert result["richest_manager"]["balance"] == (
        20_000_000
    )


def test_league_intelligence_builds_summary(
    client,
    db_session,
):
    league = create_test_league(db_session)

    first_member = add_member_to_league(
        db_session,
        league=league,
        suffix=1,
        username="manager_uno",
        team_name="Equipo uno",
        balance=10_000_000,
        total_points=150,
        ranking_position=1,
    )

    second_member = add_member_to_league(
        db_session,
        league=league,
        suffix=2,
        username="manager_dos",
        team_name="Equipo dos",
        balance=5_000_000,
        total_points=100,
        ranking_position=2,
    )

    add_test_squad_player(
        db_session,
        league_member=first_member,
        biwenger_id=95_001,
        name="Jugador uno",
        position="defender",
        prices=[4_000_000, 5_000_000],
        points=[50, 70],
        averages=[5.0, 6.0],
        current_value=5_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=second_member,
        biwenger_id=95_002,
        name="Jugador dos",
        position="forward",
        prices=[5_000_000, 6_000_000],
        points=[60, 80],
        averages=[5.5, 6.5],
        current_value=6_000_000,
        injured=True,
    )

    response = client.get(
        f"/league-intelligence/leagues/{league.id}"
    )

    assert response.status_code == 200

    summary = response.json()["summary"]

    assert summary["members_count"] == 2
    assert summary["players_count"] == 2
    assert summary["total_squad_value"] == 11_000_000
    assert summary["total_balances"] == 15_000_000
    assert summary["total_wealth"] == 26_000_000
    assert summary["injured_players_count"] == 1