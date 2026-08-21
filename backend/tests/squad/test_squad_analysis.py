from app.models.competition import Competition
from app.models.league import League
from app.models.league_member import LeagueMember
from app.models.squad_player import SquadPlayer
from app.models.user import User
from tests.helpers.player_factory import create_test_player
from app.core.security import hash_password


def create_league_member(
    db_session,
    *,
    balance: int = 10_000_000,
) -> LeagueMember:
    competition = Competition(
        name="Competición de prueba",
        country="España",
        season="2026/2027",
    )

    user = User(
    external_id=10001,
    username="usuario_prueba",
    email="usuario@example.com",
    hashed_password=hash_password("password123"),
)

    db_session.add_all([
        competition,
        user,
    ])
    db_session.flush()

    league = League(
        external_id=20001,
        name="Liga de prueba",
        competition_id=competition.id,
        current_matchday=1,
    )

    db_session.add(league)
    db_session.flush()

    league_member = LeagueMember(
        external_id=30001,
        league_id=league.id,
        user_id=user.id,
        team_name="Equipo Inteligente",
        balance=balance,
        total_points=150,
        ranking_position=2,
    )

    db_session.add(league_member)
    db_session.commit()
    db_session.refresh(league_member)

    return league_member


def add_player_to_squad(
    db_session,
    *,
    league_member: LeagueMember,
    biwenger_id: int,
    name: str,
    position: str,
    prices: list[int],
    points: list[int],
    averages: list[float],
    current_value: int,
    injured: bool = False,
    is_captain: bool = False,
) -> SquadPlayer:
    player = create_test_player(
        db_session,
        biwenger_id=biwenger_id,
        name=name,
        position=position,
        prices=prices,
        points=points,
        averages=averages,
    )

    player.injured = injured

    squad_player = SquadPlayer(
        league_member_id=league_member.id,
        player_id=player.id,
        purchase_price=prices[0],
        current_value=current_value,
        is_captain=is_captain,
        is_transferable=False,
    )

    db_session.add(squad_player)
    db_session.commit()
    db_session.refresh(squad_player)

    return squad_player


def test_squad_analysis_returns_404_for_missing_member(client):
    response = client.get(
        "/squads/members/999/analysis"
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Miembro de liga no encontrado."
    }


def test_squad_analysis_without_players(
    client,
    db_session,
):
    league_member = create_league_member(
        db_session,
        balance=12_000_000,
    )

    response = client.get(
        f"/squads/members/{league_member.id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["players_count"] == 0
    assert result["squad_value"] == 0
    assert result["balance"] == 12_000_000
    assert result["total_wealth"] == 12_000_000
    assert result["average_score"] == 0.0
    assert result["overall_score"] == 0
    assert result["captain"] is None
    assert result["best_players"] == []
    assert result["recommended_sales"] == []
    assert "La plantilla no tiene jugadores." in result["weaknesses"]


def test_squad_analysis_calculates_financial_values(
    client,
    db_session,
):
    league_member = create_league_member(
        db_session,
        balance=10_000_000,
    )

    add_player_to_squad(
        db_session,
        league_member=league_member,
        biwenger_id=11001,
        name="Jugador uno",
        position="goalkeeper",
        prices=[4_000_000, 5_000_000],
        points=[50, 70],
        averages=[5.0, 6.0],
        current_value=5_000_000,
        is_captain=True,
    )

    add_player_to_squad(
        db_session,
        league_member=league_member,
        biwenger_id=11002,
        name="Jugador dos",
        position="defender",
        prices=[6_000_000, 7_000_000],
        points=[60, 80],
        averages=[5.5, 6.5],
        current_value=7_000_000,
    )

    response = client.get(
        f"/squads/members/{league_member.id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["players_count"] == 2
    assert result["squad_value"] == 12_000_000
    assert result["balance"] == 10_000_000
    assert result["total_wealth"] == 22_000_000

    assert result["position_distribution"] == {
        "goalkeeper": 1,
        "defender": 1,
    }

    assert result["captain"]["player_name"] == "Jugador uno"


def test_squad_analysis_detects_injured_players(
    client,
    db_session,
):
    league_member = create_league_member(db_session)

    add_player_to_squad(
        db_session,
        league_member=league_member,
        biwenger_id=12001,
        name="Jugador lesionado",
        position="forward",
        prices=[5_000_000, 5_500_000],
        points=[40, 50],
        averages=[4.5, 5.0],
        current_value=5_500_000,
        injured=True,
    )

    response = client.get(
        f"/squads/members/{league_member.id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["injured_players_count"] == 1

    assert (
        "Hay 1 jugador(es) lesionado(s)."
        in result["weaknesses"]
    )


def test_squad_analysis_recommends_low_score_sales(
    client,
    db_session,
):
    league_member = create_league_member(db_session)

    add_player_to_squad(
        db_session,
        league_member=league_member,
        biwenger_id=13001,
        name="Jugador para vender",
        position="midfielder",
        prices=[
            10_000_000,
            8_000_000,
            6_000_000,
        ],
        points=[
            20,
            15,
            10,
        ],
        averages=[
            2.8,
            2.2,
            1.5,
        ],
        current_value=6_000_000,
    )

    response = client.get(
        f"/squads/members/{league_member.id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert len(result["recommended_sales"]) == 1
    assert (
        result["recommended_sales"][0]["player_name"]
        == "Jugador para vender"
    )
    assert result["recommended_sales"][0]["action"] == "sell"


def test_squad_analysis_orders_best_and_worst_players(
    client,
    db_session,
):
    league_member = create_league_member(db_session)

    add_player_to_squad(
        db_session,
        league_member=league_member,
        biwenger_id=14001,
        name="Jugador excelente",
        position="forward",
        prices=[
            3_000_000,
            4_000_000,
            5_000_000,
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
        current_value=5_000_000,
    )

    add_player_to_squad(
        db_session,
        league_member=league_member,
        biwenger_id=14002,
        name="Jugador débil",
        position="defender",
        prices=[
            9_000_000,
            7_000_000,
            5_000_000,
        ],
        points=[
            25,
            18,
            10,
        ],
        averages=[
            3.0,
            2.2,
            1.5,
        ],
        current_value=5_000_000,
    )

    response = client.get(
        f"/squads/members/{league_member.id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert (
        result["best_players"][0]["player_name"]
        == "Jugador excelente"
    )

    assert (
        result["worst_players"][0]["player_name"]
        == "Jugador débil"
    )

    assert (
        result["best_players"][0]["score"]
        >= result["worst_players"][0]["score"]
    )