from app.core.security import hash_password
from app.models.league_member import LeagueMember
from app.models.rival_profile import RivalProfile
from app.models.user import User
from app.services.intelligence import (
    LeagueMarketIntelligenceService,
)
from tests.helpers.league_factory import (
    add_test_market_player,
    add_test_squad_player,
    create_test_league_member,
)


def add_member_to_existing_league(
    db_session,
    *,
    league_id: int,
    suffix: int,
    balance: int,
) -> LeagueMember:
    user = User(
        external_id=500_000 + suffix,
        username=f"manager_mercado_{suffix}",
        email=f"manager_mercado_{suffix}@example.com",
        hashed_password=hash_password("Password123!"),
        is_active=True,
        is_superuser=False,
    )

    db_session.add(user)
    db_session.flush()

    member = LeagueMember(
        external_id=510_000 + suffix,
        league_id=league_id,
        user_id=user.id,
        team_name=f"Equipo mercado {suffix}",
        balance=balance,
        total_points=0,
        ranking_position=None,
    )

    db_session.add(member)
    db_session.commit()
    db_session.refresh(member)

    return member


def create_market_intelligence_service_without_profile_rebuild(
) -> LeagueMarketIntelligenceService:
    service = LeagueMarketIntelligenceService()

    service.rival_profile_builder.build_for_league = (
        lambda **kwargs: []
    )

    return service


def test_market_intelligence_returns_404_for_missing_league(
    client,
):
    response = client.get(
        "/league-market-intelligence/leagues/999"
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Liga no encontrada."
    }


def test_market_intelligence_without_market_players(
    client,
    db_session,
):
    member = create_test_league_member(
        db_session
    )

    response = client.get(
        "/league-market-intelligence/leagues/"
        f"{member.league_id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["summary"] == {
        "active_market_players": 0,
        "high_pressure_players": 0,
        "critical_pressure_players": 0,
        "average_competitors": 0.0,
        "average_high_threat_bidders": 0.0,
    }

    assert result["market_players"] == []


def test_market_intelligence_detects_affordable_manager(
    client,
    db_session,
):
    seller = create_test_league_member(
        db_session,
        competition_external_suffix=1,
        balance=1_000_000,
    )

    buyer = add_member_to_existing_league(
        db_session,
        league_id=seller.league_id,
        suffix=2,
        balance=20_000_000,
    )

    add_test_market_player(
        db_session,
        league_member=seller,
        biwenger_id=401_001,
        name="Delantero del mercado",
        position="forward",
        prices=[
            5_000_000,
            6_000_000,
        ],
        points=[
            60,
            80,
        ],
        averages=[
            6.0,
            7.0,
        ],
        asking_price=8_000_000,
        external_id=401_100,
    )

    response = client.get(
        "/league-market-intelligence/leagues/"
        f"{seller.league_id}"
    )

    assert response.status_code == 200

    player = response.json()["market_players"][0]

    assert player["affordable_managers_count"] == 1

    assert (
        player["probable_bidders"][0]["league_member_id"]
        == buyer.id
    )

    assert (
        player["probable_bidders"][0]["can_afford"]
        is True
    )

    assert (
        player["probable_bidders"][0]["bid_probability"]
        > 0
    )

    assert (
        player["probable_bidders"][0]["probable_maximum_bid"]
        >= player["asking_price"]
    )


def test_market_intelligence_detects_positional_need(
    client,
    db_session,
):
    seller = create_test_league_member(
        db_session,
        competition_external_suffix=1,
        balance=1_000_000,
    )

    buyer = add_member_to_existing_league(
        db_session,
        league_id=seller.league_id,
        suffix=2,
        balance=20_000_000,
    )

    add_test_squad_player(
        db_session,
        league_member=buyer,
        biwenger_id=402_001,
        name="Único delantero",
        position="forward",
        prices=[
            3_000_000,
            3_500_000,
        ],
        points=[
            30,
            40,
        ],
        averages=[
            3.0,
            4.0,
        ],
        current_value=3_500_000,
    )

    add_test_market_player(
        db_session,
        league_member=seller,
        biwenger_id=402_002,
        name="Delantero necesario",
        position="forward",
        prices=[
            5_000_000,
            6_000_000,
        ],
        points=[
            60,
            80,
        ],
        averages=[
            6.0,
            7.0,
        ],
        asking_price=7_000_000,
        external_id=402_100,
    )

    response = client.get(
        "/league-market-intelligence/leagues/"
        f"{seller.league_id}"
    )

    assert response.status_code == 200

    player = response.json()["market_players"][0]
    bidder = player["probable_bidders"][0]

    assert bidder["league_member_id"] == buyer.id
    assert bidder["positional_need"] is True

    assert (
        bidder["current_players_in_position"]
        == 1
    )

    assert (
        player["interested_managers_count"]
        == 1
    )

    assert bidder["bid_probability"] > 0


def test_market_intelligence_orders_by_urgency(
    client,
    db_session,
):
    seller = create_test_league_member(
        db_session,
        competition_external_suffix=1,
        balance=1_000_000,
    )

    for suffix in range(2, 5):
        add_member_to_existing_league(
            db_session,
            league_id=seller.league_id,
            suffix=suffix,
            balance=20_000_000,
        )

    add_test_market_player(
        db_session,
        league_member=seller,
        biwenger_id=403_001,
        name="Jugador con competencia",
        position="midfielder",
        prices=[
            5_000_000,
            6_000_000,
        ],
        points=[
            60,
            80,
        ],
        averages=[
            6.0,
            7.0,
        ],
        asking_price=6_000_000,
        external_id=403_100,
    )

    add_test_market_player(
        db_session,
        league_member=seller,
        biwenger_id=403_002,
        name="Jugador sin competencia",
        position="defender",
        prices=[
            15_000_000,
            16_000_000,
        ],
        points=[
            80,
            100,
        ],
        averages=[
            7.0,
            8.0,
        ],
        asking_price=30_000_000,
        external_id=403_101,
    )

    response = client.get(
        "/league-market-intelligence/leagues/"
        f"{seller.league_id}"
    )

    assert response.status_code == 200

    players = response.json()["market_players"]

    assert len(players) == 2

    assert players[0]["player_name"] == (
        "Jugador con competencia"
    )

    assert (
        players[0]["affordable_managers_count"]
        == 3
    )

    assert (
        players[0]["interested_managers_count"]
        == 3
    )

    assert (
        players[0]["urgency_score"]
        > players[1]["urgency_score"]
    )

    assert (
        players[1]["affordable_managers_count"]
        == 0
    )


def test_market_intelligence_excludes_seller_from_bidders(
    client,
    db_session,
):
    seller = create_test_league_member(
        db_session,
        competition_external_suffix=1,
        balance=20_000_000,
    )

    buyer = add_member_to_existing_league(
        db_session,
        league_id=seller.league_id,
        suffix=2,
        balance=20_000_000,
    )

    market_entry = add_test_market_player(
        db_session,
        league_member=seller,
        biwenger_id=404_001,
        name="Jugador vendido por usuario",
        position="defender",
        prices=[
            4_000_000,
            5_000_000,
        ],
        points=[
            50,
            70,
        ],
        averages=[
            5.0,
            6.0,
        ],
        asking_price=6_000_000,
        external_id=404_100,
    )

    market_entry.seller_member_id = seller.id
    db_session.commit()

    response = client.get(
        "/league-market-intelligence/leagues/"
        f"{seller.league_id}"
    )

    assert response.status_code == 200

    player = response.json()["market_players"][0]

    bidder_ids = {
        bidder["league_member_id"]
        for bidder in player["probable_bidders"]
    }

    assert seller.id not in bidder_ids
    assert buyer.id in bidder_ids


def test_market_intelligence_ignores_inactive_market_players(
    client,
    db_session,
):
    member = create_test_league_member(
        db_session,
        balance=20_000_000,
    )

    add_test_market_player(
        db_session,
        league_member=member,
        biwenger_id=405_001,
        name="Jugador inactivo",
        position="midfielder",
        prices=[
            4_000_000,
            5_000_000,
        ],
        points=[
            50,
            70,
        ],
        averages=[
            5.0,
            6.0,
        ],
        asking_price=6_000_000,
        external_id=405_100,
        status="expired",
    )

    response = client.get(
        "/league-market-intelligence/leagues/"
        f"{member.league_id}"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["market_players"] == []

    assert (
        result["summary"]["active_market_players"]
        == 0
    )

    assert (
        result["summary"]["average_high_threat_bidders"]
        == 0.0
    )


def test_market_intelligence_includes_rival_profile_data(
    db_session,
):
    seller = create_test_league_member(
        db_session,
        competition_external_suffix=1,
        balance=1_000_000,
    )

    buyer = add_member_to_existing_league(
        db_session,
        league_id=seller.league_id,
        suffix=2,
        balance=20_000_000,
    )

    profile = RivalProfile(
        league_member_id=buyer.id,
        transfers_count=10,
        purchases_count=10,
        sales_count=0,
        total_purchase_spending=150_000_000,
        total_sales_income=0,
        average_purchase_price=15_000_000.0,
        average_sale_price=0.0,
        aggressiveness=0.90,
        activity_level=0.80,
        spending_index=0.75,
        liquidity_index=1.0,
        risk_index=0.80,
        speculation_index=0.0,
        preferred_position="forward",
        profile_type="aggressive",
        confidence=1.0,
        analyzed_transfers_count=10,
    )

    db_session.add(profile)
    db_session.commit()

    add_test_market_player(
        db_session,
        league_member=seller,
        biwenger_id=406_001,
        name="Delantero disputado",
        position="forward",
        prices=[
            5_000_000,
            6_000_000,
        ],
        points=[
            60,
            80,
        ],
        averages=[
            6.0,
            7.0,
        ],
        asking_price=8_000_000,
        external_id=406_100,
    )

    service = (
        create_market_intelligence_service_without_profile_rebuild()
    )

    result = service.get_market_intelligence(
        db_session,
        league_id=seller.league_id,
    )

    assert result is not None
    assert result.market_players

    bidder = (
        result.market_players[0]
        .probable_bidders[0]
    )

    assert bidder.league_member_id == buyer.id
    assert bidder.profile_type == "aggressive"
    assert bidder.profile_confidence == 1.0
    assert bidder.aggressiveness == 0.9

    assert bidder.threat_level in {
        "high",
        "critical",
    }

    assert bidder.bid_probability >= 0.60

    assert (
        "Su perfil es aggressive"
        in bidder.explanation
    )


def test_market_intelligence_estimates_maximum_bid(
    db_session,
):
    seller = create_test_league_member(
        db_session,
        competition_external_suffix=1,
        balance=1_000_000,
    )

    buyer = add_member_to_existing_league(
        db_session,
        league_id=seller.league_id,
        suffix=2,
        balance=20_000_000,
    )

    profile = RivalProfile(
        league_member_id=buyer.id,
        transfers_count=10,
        purchases_count=10,
        sales_count=0,
        total_purchase_spending=160_000_000,
        total_sales_income=0,
        average_purchase_price=16_000_000.0,
        average_sale_price=0.0,
        aggressiveness=0.90,
        activity_level=0.80,
        spending_index=0.80,
        liquidity_index=1.0,
        risk_index=0.80,
        speculation_index=0.0,
        preferred_position="midfielder",
        profile_type="aggressive",
        confidence=1.0,
        analyzed_transfers_count=10,
    )

    db_session.add(profile)
    db_session.commit()

    add_test_market_player(
        db_session,
        league_member=seller,
        biwenger_id=407_001,
        name="Jugador con sobrepuja",
        position="midfielder",
        prices=[
            5_000_000,
            6_000_000,
        ],
        points=[
            60,
            80,
        ],
        averages=[
            6.0,
            7.0,
        ],
        asking_price=8_000_000,
        external_id=407_100,
    )

    service = (
        create_market_intelligence_service_without_profile_rebuild()
    )

    result = service.get_market_intelligence(
        db_session,
        league_id=seller.league_id,
    )

    assert result is not None
    assert result.market_players

    bidder = (
        result.market_players[0]
        .probable_bidders[0]
    )

    assert bidder.league_member_id == buyer.id

    assert (
        bidder.probable_maximum_bid
        > 8_000_000
    )

    assert (
        bidder.probable_maximum_bid
        <= buyer.balance
    )


def test_market_intelligence_orders_aggressive_bidder_first(
    db_session,
):
    seller = create_test_league_member(
        db_session,
        competition_external_suffix=1,
        balance=1_000_000,
    )

    aggressive_buyer = add_member_to_existing_league(
        db_session,
        league_id=seller.league_id,
        suffix=2,
        balance=20_000_000,
    )

    conservative_buyer = add_member_to_existing_league(
        db_session,
        league_id=seller.league_id,
        suffix=3,
        balance=20_000_000,
    )

    aggressive_profile = RivalProfile(
        league_member_id=aggressive_buyer.id,
        transfers_count=10,
        purchases_count=10,
        sales_count=0,
        total_purchase_spending=160_000_000,
        total_sales_income=0,
        average_purchase_price=16_000_000.0,
        average_sale_price=0.0,
        profile_type="aggressive",
        confidence=1.0,
        aggressiveness=0.90,
        activity_level=0.90,
        spending_index=0.80,
        liquidity_index=1.0,
        risk_index=0.80,
        speculation_index=0.0,
        preferred_position="defender",
        analyzed_transfers_count=10,
    )

    conservative_profile = RivalProfile(
        league_member_id=conservative_buyer.id,
        transfers_count=2,
        purchases_count=1,
        sales_count=1,
        total_purchase_spending=4_000_000,
        total_sales_income=4_000_000,
        average_purchase_price=4_000_000.0,
        average_sale_price=4_000_000.0,
        profile_type="conservative",
        confidence=1.0,
        aggressiveness=0.10,
        activity_level=0.10,
        spending_index=0.20,
        liquidity_index=1.0,
        risk_index=0.10,
        speculation_index=0.0,
        preferred_position=None,
        analyzed_transfers_count=2,
    )

    db_session.add_all(
        [
            aggressive_profile,
            conservative_profile,
        ]
    )

    db_session.commit()

    add_test_market_player(
        db_session,
        league_member=seller,
        biwenger_id=408_001,
        name="Jugador para comparar pujadores",
        position="defender",
        prices=[
            5_000_000,
            6_000_000,
        ],
        points=[
            60,
            80,
        ],
        averages=[
            6.0,
            7.0,
        ],
        asking_price=8_000_000,
        external_id=408_100,
    )

    service = (
        create_market_intelligence_service_without_profile_rebuild()
    )

    result = service.get_market_intelligence(
        db_session,
        league_id=seller.league_id,
    )

    assert result is not None
    assert result.market_players

    bidders = (
        result.market_players[0]
        .probable_bidders
    )

    assert len(bidders) == 2

    assert (
        bidders[0].league_member_id
        == aggressive_buyer.id
    )

    assert (
        bidders[1].league_member_id
        == conservative_buyer.id
    )

    assert (
        bidders[0].bid_probability
        > bidders[1].bid_probability
    )

    assert (
        bidders[0].probable_maximum_bid
        > bidders[1].probable_maximum_bid
    )