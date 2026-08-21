import pytest
from fastapi import HTTPException

from app.api.dependencies.access import (
    get_accessible_league,
    get_owned_league_member,
)
from app.core.security import hash_password
from app.models.user import User
from tests.helpers.league_factory import (
    create_test_league_member,
)


def create_test_superuser(
    db_session,
) -> User:
    user = User(
        external_id=99_999,
        username="superusuario",
        email="superusuario@example.com",
        hashed_password=hash_password("Password123!"),
        is_active=True,
        is_superuser=True,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def test_owned_league_member_allows_owner(
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        competition_external_suffix=1,
    )

    result = get_owned_league_member(
        league_member_id=league_member.id,
        current_user=league_member.user,
        db=db_session,
    )

    assert result.id == league_member.id
    assert result.user_id == league_member.user_id


def test_owned_league_member_rejects_other_user(
    db_session,
):
    first_member = create_test_league_member(
        db_session,
        competition_external_suffix=1,
    )

    second_member = create_test_league_member(
        db_session,
        competition_external_suffix=2,
    )

    with pytest.raises(HTTPException) as error:
        get_owned_league_member(
            league_member_id=second_member.id,
            current_user=first_member.user,
            db=db_session,
        )

    assert error.value.status_code == 403
    assert error.value.detail == (
        "No tienes acceso a este miembro de liga."
    )


def test_owned_league_member_returns_404_when_missing(
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        competition_external_suffix=1,
    )

    with pytest.raises(HTTPException) as error:
        get_owned_league_member(
            league_member_id=999,
            current_user=league_member.user,
            db=db_session,
        )

    assert error.value.status_code == 404
    assert error.value.detail == (
        "Miembro de liga no encontrado."
    )


def test_accessible_league_allows_member(
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        competition_external_suffix=1,
    )

    result = get_accessible_league(
        league_id=league_member.league_id,
        current_user=league_member.user,
        db=db_session,
    )

    assert result.id == league_member.league_id


def test_accessible_league_rejects_non_member(
    db_session,
):
    first_member = create_test_league_member(
        db_session,
        competition_external_suffix=1,
    )

    second_member = create_test_league_member(
        db_session,
        competition_external_suffix=2,
    )

    with pytest.raises(HTTPException) as error:
        get_accessible_league(
            league_id=second_member.league_id,
            current_user=first_member.user,
            db=db_session,
        )

    assert error.value.status_code == 403
    assert error.value.detail == (
        "No tienes acceso a esta liga."
    )


def test_superuser_can_access_other_members_and_leagues(
    db_session,
):
    league_member = create_test_league_member(
        db_session,
        competition_external_suffix=1,
    )

    superuser = create_test_superuser(db_session)

    member_result = get_owned_league_member(
        league_member_id=league_member.id,
        current_user=superuser,
        db=db_session,
    )

    league_result = get_accessible_league(
        league_id=league_member.league_id,
        current_user=superuser,
        db=db_session,
    )

    assert member_result.id == league_member.id
    assert league_result.id == league_member.league_id