from datetime import datetime, timedelta, timezone

from app.core.security import hash_password
from app.models.league_member import LeagueMember
from app.models.player import Player
from app.models.rival_profile import RivalProfile
from app.models.transfer import Transfer
from app.models.user import User
from app.services.intelligence import RivalProfileBuilder
from tests.helpers.league_factory import (
    create_test_league_member,
)


def add_member_to_same_league(
    db_session,
    *,
    league_id: int,
    suffix: int,
    balance: int = 10_000_000,
) -> LeagueMember:
    user = User(
        external_id=600_000 + suffix,
        username=f"rival_profile_{suffix}",
        email=f"rival_profile_{suffix}@example.com",
        hashed_password=hash_password("Password123!"),
        is_active=True,
        is_superuser=False,
    )

    db_session.add(user)
    db_session.flush()

    member = LeagueMember(
        external_id=610_000 + suffix,
        league_id=league_id,
        user_id=user.id,
        team_name=f"Equipo perfil {suffix}",
        balance=balance,
        total_points=0,
        ranking_position=None,
    )

    db_session.add(member)
    db_session.commit()
    db_session.refresh(member)

    return member


def create_transfer_player(
    db_session,
    *,
    biwenger_id: int,
    position: str,
) -> Player:
    player = Player(
        biwenger_id=biwenger_id,
        name=f"Jugador {biwenger_id}",
        team="Equipo de prueba",
        team_id=None,
        position=position,
        price=5_000_000,
        points=50,
        average_points=5.0,
        injured=False,
        status="ok",
    )

    db_session.add(player)
    db_session.flush()

    return player


def add_transfer(
    db_session,
    *,
    league_id: int,
    player: Player,
    external_id: int,
    price: int,
    buyer_member_id: int | None,
    seller_member_id: int | None,
    days_ago: int = 0,
) -> Transfer:
    transfer = Transfer(
        external_id=external_id,
        league_id=league_id,
        player_id=player.id,
        buyer_member_id=buyer_member_id,
        seller_member_id=seller_member_id,
        price=price,
        transfer_type="purchase",
        executed_at=(
            datetime.now(timezone.utc)
            - timedelta(days=days_ago)
        ),
    )

    db_session.add(transfer)
    db_session.commit()
    db_session.refresh(transfer)

    return transfer


def test_rival_profile_builder_returns_none_for_missing_member(
    db_session,
):
    result = RivalProfileBuilder().build_for_member(
        db_session,
        league_member_id=999,
    )

    assert result is None


def test_rival_profile_builder_creates_empty_profile(
    db_session,
):
    member = create_test_league_member(
        db_session,
        balance=12_000_000,
    )

    profile = RivalProfileBuilder().build_for_member(
        db_session,
        league_member_id=member.id,
    )

    assert profile is not None
    assert profile.league_member_id == member.id
    assert profile.transfers_count == 0
    assert profile.purchases_count == 0
    assert profile.sales_count == 0
    assert profile.profile_type == "unknown"
    assert profile.preferred_position is None
    assert profile.confidence == 0.0
    assert profile.liquidity_index == 0.6


def test_rival_profile_builder_counts_purchases_and_sales(
    db_session,
):
    member = create_test_league_member(
        db_session,
        balance=5_000_000,
    )

    rival = add_member_to_same_league(
        db_session,
        league_id=member.league_id,
        suffix=2,
    )

    purchased_player = create_transfer_player(
        db_session,
        biwenger_id=620_001,
        position="midfielder",
    )

    sold_player = create_transfer_player(
        db_session,
        biwenger_id=620_002,
        position="defender",
    )

    add_transfer(
        db_session,
        league_id=member.league_id,
        player=purchased_player,
        external_id=621_001,
        price=8_000_000,
        buyer_member_id=member.id,
        seller_member_id=rival.id,
        days_ago=2,
    )

    add_transfer(
        db_session,
        league_id=member.league_id,
        player=sold_player,
        external_id=621_002,
        price=6_000_000,
        buyer_member_id=rival.id,
        seller_member_id=member.id,
        days_ago=1,
    )

    profile = RivalProfileBuilder().build_for_member(
        db_session,
        league_member_id=member.id,
    )

    assert profile is not None
    assert profile.transfers_count == 2
    assert profile.purchases_count == 1
    assert profile.sales_count == 1

    assert profile.total_purchase_spending == 8_000_000
    assert profile.total_sales_income == 6_000_000

    assert profile.average_purchase_price == 8_000_000.0
    assert profile.average_sale_price == 6_000_000.0

    assert profile.first_transfer_at is not None
    assert profile.last_transfer_at is not None


def test_rival_profile_builder_detects_preferred_position(
    db_session,
):
    member = create_test_league_member(db_session)

    rival = add_member_to_same_league(
        db_session,
        league_id=member.league_id,
        suffix=2,
    )

    positions = [
        "forward",
        "forward",
        "midfielder",
    ]

    for index, position in enumerate(
        positions,
        start=1,
    ):
        player = create_transfer_player(
            db_session,
            biwenger_id=630_000 + index,
            position=position,
        )

        add_transfer(
            db_session,
            league_id=member.league_id,
            player=player,
            external_id=631_000 + index,
            price=5_000_000,
            buyer_member_id=member.id,
            seller_member_id=rival.id,
        )

    profile = RivalProfileBuilder().build_for_member(
        db_session,
        league_member_id=member.id,
    )

    assert profile is not None
    assert profile.preferred_position == "forward"


def test_rival_profile_builder_classifies_aggressive_manager(
    db_session,
):
    member = create_test_league_member(
        db_session,
        balance=1_000_000,
    )

    rival = add_member_to_same_league(
        db_session,
        league_id=member.league_id,
        suffix=2,
    )

    for index in range(10):
        player = create_transfer_player(
            db_session,
            biwenger_id=640_000 + index,
            position="forward",
        )

        add_transfer(
            db_session,
            league_id=member.league_id,
            player=player,
            external_id=641_000 + index,
            price=15_000_000,
            buyer_member_id=member.id,
            seller_member_id=rival.id,
        )

    profile = RivalProfileBuilder().build_for_member(
        db_session,
        league_member_id=member.id,
    )

    assert profile is not None
    assert profile.profile_type == "aggressive"
    assert profile.aggressiveness >= 0.60
    assert profile.risk_index > 0.50
    assert profile.confidence == 1.0


def test_rival_profile_builder_updates_existing_profile(
    db_session,
):
    member = create_test_league_member(db_session)

    builder = RivalProfileBuilder()

    first_profile = builder.build_for_member(
        db_session,
        league_member_id=member.id,
    )

    assert first_profile is not None

    profile_id = first_profile.id

    rival = add_member_to_same_league(
        db_session,
        league_id=member.league_id,
        suffix=2,
    )

    player = create_transfer_player(
        db_session,
        biwenger_id=650_001,
        position="defender",
    )

    add_transfer(
        db_session,
        league_id=member.league_id,
        player=player,
        external_id=651_001,
        price=7_000_000,
        buyer_member_id=member.id,
        seller_member_id=rival.id,
    )

    updated_profile = builder.build_for_member(
        db_session,
        league_member_id=member.id,
    )

    assert updated_profile is not None
    assert updated_profile.id == profile_id
    assert updated_profile.transfers_count == 1

    profile_count = (
        db_session.query(RivalProfile)
        .filter(
            RivalProfile.league_member_id == member.id
        )
        .count()
    )

    assert profile_count == 1


def test_rival_profile_builder_builds_entire_league(
    db_session,
):
    first_member = create_test_league_member(
        db_session,
        balance=5_000_000,
    )

    second_member = add_member_to_same_league(
        db_session,
        league_id=first_member.league_id,
        suffix=2,
        balance=15_000_000,
    )

    profiles = RivalProfileBuilder().build_for_league(
        db_session,
        league_id=first_member.league_id,
    )

    profile_member_ids = {
        profile.league_member_id
        for profile in profiles
    }

    assert first_member.id in profile_member_ids
    assert second_member.id in profile_member_ids
    assert len(profiles) == 2