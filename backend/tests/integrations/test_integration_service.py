from app.core.credentials import CredentialCipher
from app.core.security import hash_password
from app.models.external_connection import ExternalConnection
from app.models.user import User
from app.schemas.integration import BiwengerConnectRequest
from app.services.integration_service import IntegrationService


class FakeBiwengerClient:
    def __init__(self, *, email: str, password: str) -> None:
        assert email == "manager@example.com"
        assert password == "BiwengerSecret123!"

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def login(self):
        return {"status": 200}

    def get_account(self):
        return {
            "data": {
                "leagues": [
                    {
                        "id": 700,
                        "league": {
                            "id": 800,
                            "competition": "la-liga",
                            "scoreID": 5,
                        },
                    }
                ]
            }
        }


def create_user(db_session) -> User:
    user = User(
        username="integration_user",
        email="integration@example.com",
        hashed_password=hash_password("Password123!"),
        is_active=True,
        is_superuser=False,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_credential_cipher_round_trip():
    cipher = CredentialCipher("test-encryption-secret")
    encrypted = cipher.encrypt({"password": "very-secret"})

    assert "very-secret" not in encrypted
    assert cipher.decrypt(encrypted) == {"password": "very-secret"}


def test_biwenger_connection_is_encrypted_and_user_scoped(
    db_session,
    monkeypatch,
):
    user = create_user(db_session)
    monkeypatch.setattr(
        "app.services.integration_service.BiwengerClient",
        FakeBiwengerClient,
    )
    service = IntegrationService(
        CredentialCipher("test-encryption-secret")
    )

    result = service.connect_biwenger(
        db_session,
        user=user,
        request=BiwengerConnectRequest(
            email="manager@example.com",
            password="BiwengerSecret123!",
        ),
    )

    connection = db_session.query(ExternalConnection).one()
    assert result.connected is True
    assert result.league_id == 800
    assert result.user_id == 700
    assert connection.user_id == user.id
    assert "BiwengerSecret123!" not in connection.encrypted_credentials

    context = service.get_biwenger_context(db_session, user=user)
    assert context["email"] == "manager@example.com"
    assert context["password"] == "BiwengerSecret123!"
    assert context["league_id"] == 800
    assert context["user_id"] == 700


def test_integrations_require_authentication(anonymous_client):
    response = anonymous_client.get("/integrations")
    assert response.status_code == 401
