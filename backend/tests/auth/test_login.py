from app.core.security import hash_password
from app.models.user import User


def create_auth_user(
    db_session,
    *,
    email: str = "login@example.com",
    password: str = "Password123!",
    is_active: bool = True,
) -> User:
    user = User(
        username="usuario_login",
        email=email,
        hashed_password=hash_password(password),
        is_active=is_active,
        is_superuser=False,
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


def test_login_returns_access_token(
    client,
    db_session,
):
    create_auth_user(db_session)

    response = client.post(
        "/auth/login",
        json={
            "email": "login@example.com",
            "password": "Password123!",
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["token_type"] == "bearer"
    assert isinstance(result["access_token"], str)
    assert result["access_token"]


def test_login_rejects_wrong_password(
    client,
    db_session,
):
    create_auth_user(db_session)

    response = client.post(
        "/auth/login",
        json={
            "email": "login@example.com",
            "password": "PasswordIncorrecta!",
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Credenciales incorrectas."
    }


def test_login_rejects_missing_user(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "inexistente@example.com",
            "password": "Password123!",
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Credenciales incorrectas."
    }


def test_login_rejects_inactive_user(
    client,
    db_session,
):
    create_auth_user(
        db_session,
        is_active=False,
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "login@example.com",
            "password": "Password123!",
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "El usuario está desactivado."
    }


def test_me_returns_authenticated_user(
    client,
    db_session,
):
    user = create_auth_user(db_session)

    login_response = client.post(
        "/auth/login",
        json={
            "email": "login@example.com",
            "password": "Password123!",
        },
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["id"] == user.id
    assert result["username"] == "usuario_login"
    assert result["email"] == "login@example.com"
    assert "hashed_password" not in result


def test_me_rejects_missing_token(anonymous_client):
    response = anonymous_client.get("/auth/me")

    assert response.status_code == 401


def test_me_rejects_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={
            "Authorization": "Bearer token-invalido",
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Token inválido o expirado."
    }
