from app.models.competition import Competition
from app.models.league import League
from app.models.league_member import LeagueMember
from app.models.market_player import MarketPlayer
from app.models.squad_player import SquadPlayer
from app.models.user import User
from tests.helpers.player_factory import create_test_player
from app.core.security import hash_password


def create_test_league_member(
    db_session,
    *,
    balance: int = 10_000_000,
    team_name: str = "Equipo de prueba",
    competition_external_suffix: int = 1,
) -> LeagueMember:
    competition = Competition(
        name=f"Competición de prueba {competition_external_suffix}",
        country="España",
        season="2026/2027",
    )

    user = User(
    external_id=10_000 + competition_external_suffix,
    username=f"usuario_{competition_external_suffix}",
    email=f"usuario_{competition_external_suffix}@example.com",
    hashed_password=hash_password("password123"),
)

    db_session.add_all([
        competition,
        user,
    ])
    db_session.flush()

    league = League(
        external_id=20_000 + competition_external_suffix,
        name=f"Liga de prueba {competition_external_suffix}",
        competition_id=competition.id,
        current_matchday=1,
    )

    db_session.add(league)
    db_session.flush()

    league_member = LeagueMember(
        external_id=30_000 + competition_external_suffix,
        league_id=league.id,
        user_id=user.id,
        team_name=team_name,
        balance=balance,
        total_points=0,
        ranking_position=None,
    )

    db_session.add(league_member)
    db_session.commit()
    db_session.refresh(league_member)

    return league_member


def add_test_squad_player(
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
    sell_price: int | None = None,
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
        sell_price=sell_price,
        is_captain=is_captain,
        is_transferable=False,
    )

    db_session.add(squad_player)
    db_session.commit()
    db_session.refresh(squad_player)

    return squad_player


def add_test_market_player(
    db_session,
    *,
    league_member: LeagueMember,
    biwenger_id: int,
    name: str,
    position: str,
    prices: list[int],
    points: list[int],
    averages: list[float],
    asking_price: int,
    external_id: int,
    status: str = "active",
) -> MarketPlayer:
    player = create_test_player(
        db_session,
        biwenger_id=biwenger_id,
        name=name,
        position=position,
        prices=prices,
        points=points,
        averages=averages,
    )

    market_player = MarketPlayer(
        external_id=external_id,
        league_id=league_member.league_id,
        player_id=player.id,
        seller_member_id=None,
        asking_price=asking_price,
        status=status,
    )

    db_session.add(market_player)
    db_session.commit()
    db_session.refresh(market_player)

    return market_player