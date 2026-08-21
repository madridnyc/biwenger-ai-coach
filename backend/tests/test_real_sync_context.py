import pytest

from app.api.v1.sync import _resolve_biwenger_context
from app.config.settings import settings


@pytest.fixture(autouse=True)
def reset_biwenger_context_settings(monkeypatch):
    monkeypatch.setattr(settings, "BIWENGER_LEAGUE_ID", None)
    monkeypatch.setattr(settings, "BIWENGER_USER_ID", None)
    monkeypatch.setattr(settings, "BIWENGER_COMPETITION", "la-liga")
    monkeypatch.setattr(settings, "BIWENGER_SCORE_ID", 5)


def test_resolves_direct_league_from_account_container():
    response = {
        "data": {
            "account": {
                "leagues": [
                    {
                        "id": "101",
                        "user": {"id": "202"},
                        "competition": {"slug": "la-liga"},
                        "scoreID": "6",
                    },
                ],
            },
        },
    }

    assert _resolve_biwenger_context(response) == {
        "league_id": 101,
        "user_id": 202,
        "competition": "la-liga",
        "score_id": 6,
    }


def test_resolves_nested_league_from_user_profile():
    response = {
        "data": {
            "leagues": [
                {
                    "id": 303,
                    "league": {
                        "id": 404,
                        "competition": "segunda-division",
                        "scoreId": 7,
                    },
                },
            ],
        },
    }

    assert _resolve_biwenger_context(response) == {
        "league_id": 404,
        "user_id": 303,
        "competition": "segunda-division",
        "score_id": 7,
    }


def test_rejects_configured_league_outside_account(monkeypatch):
    monkeypatch.setattr(settings, "BIWENGER_LEAGUE_ID", 999)
    response = {
        "data": {
            "leagues": [
                {
                    "id": 303,
                    "league": {"id": 404},
                },
            ],
        },
    }

    with pytest.raises(
        ValueError,
        match="no pertenece a la cuenta",
    ):
        _resolve_biwenger_context(response)
