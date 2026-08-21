from app.core.security import verify_password
from app.models.user import User


def test_register_creates_user(
    client,
    db_session,
):
    response = client.post(
        "/auth/register",
        json={
            "username": "nuevo_usuario",
            "email": "nuevo@example.com",
            "password": "Password123!",
        },
    )

    assert response.status_code == 201

    result = response.json()

    assert result["message"] == (
        "Usuario registrado correctamente."
    )

    assert result["user"]["username"] == "nuevo_usuario"
    assert result["user"]["email"] == "nuevo@example.com"
    assert result["user"]["is_active"] is True
    assert result["user"]["is_superuser"] is False

    assert "hashed_password" not in result["user"]
    assert "password" not in result["user"]

    user = (
        db_session.query(User)
        .filter(User.email == "nuevo@example.com")
        .first()
    )

    assert user is not None
    assert user.hashed_password != "Password123!"

    assert verify_password(
        "Password123!",
        user.hashed_password,
    )


def test_register_normalizes_email(
    client,
    db_session,
):
    response = client.post(
        "/auth/register",
        json={
            "username": "usuario_email",
            "email": "Usuario@Example.COM",
            "password": "Password123!",
        },
    )

    assert response.status_code == 201
    assert response.json()["user"]["email"] == (
        "usuario@example.com"
    )

    user = (
        db_session.query(User)
        .filter(User.email == "usuario@example.com")
        .first()
    )

    assert user is not None


def test_register_rejects_duplicate_username(client):
    first_response = client.post(
        "/auth/register",
        json={
            "username": "usuario_duplicado",
            "email": "primero@example.com",
            "password": "Password123!",
        },
    )

    second_response = client.post(
        "/auth/register",
        json={
            "username": "usuario_duplicado",
            "email": "segundo@example.com",
            "password": "Password123!",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert second_response.json() == {
        "detail": "El nombre de usuario ya está registrado."
    }


def test_register_rejects_duplicate_email(client):
    first_response = client.post(
        "/auth/register",
        json={
            "username": "primer_usuario",
            "email": "duplicado@example.com",
            "password": "Password123!",
        },
    )

    second_response = client.post(
        "/auth/register",
        json={
            "username": "segundo_usuario",
            "email": "duplicado@example.com",
            "password": "Password123!",
        },
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert second_response.json() == {
        "detail": "El correo electrónico ya está registrado."
    }


def test_register_rejects_invalid_email(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "usuario_prueba",
            "email": "correo-no-valido",
            "password": "Password123!",
        },
    )

    assert response.status_code == 422


def test_register_rejects_short_username(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "ab",
            "email": "usuario@example.com",
            "password": "Password123!",
        },
    )

    assert response.status_code == 422


def test_register_rejects_short_password(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "usuario_prueba",
            "email": "usuario@example.com",
            "password": "1234567",
        },
    )

    assert response.status_code == 422