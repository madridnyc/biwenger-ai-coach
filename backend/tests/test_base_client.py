import httpx
import pytest

from app.clients.base import BaseAPIClient
from app.clients.exceptions import (
    APIConnectionError,
    APIResponseError,
)


def test_get_returns_json_response():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/players"

        return httpx.Response(
            status_code=200,
            json={
                "players": [
                    {
                        "id": 1,
                        "name": "Jugador de prueba",
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)

    with BaseAPIClient(
        base_url="https://api.example.com",
        transport=transport,
    ) as client:
        result = client.get("/players")

    assert result == {
        "players": [
            {
                "id": 1,
                "name": "Jugador de prueba",
            }
        ]
    }


def test_post_sends_json_data():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/login"

        return httpx.Response(
            status_code=200,
            json={"token": "test-token"},
        )

    transport = httpx.MockTransport(handler)

    with BaseAPIClient(
        base_url="https://api.example.com",
        transport=transport,
    ) as client:
        result = client.post(
            "/login",
            json={
                "email": "test@example.com",
                "password": "secret",
            },
        )

    assert result == {
        "token": "test-token",
    }


def test_204_response_returns_none():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=204,
        )

    transport = httpx.MockTransport(handler)

    with BaseAPIClient(
        base_url="https://api.example.com",
        transport=transport,
    ) as client:
        result = client.delete("/session")

    assert result is None


def test_http_error_raises_api_response_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=401,
            json={"detail": "Unauthorized"},
        )

    transport = httpx.MockTransport(handler)

    with BaseAPIClient(
        base_url="https://api.example.com",
        transport=transport,
    ) as client:
        with pytest.raises(APIResponseError) as error:
            client.get("/private")

    assert error.value.status_code == 401
    assert str(error.value) == (
        "La API respondió con el código 401."
    )


def test_invalid_json_raises_api_response_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200,
            content=b"not-json",
            headers={
                "content-type": "text/plain",
            },
        )

    transport = httpx.MockTransport(handler)

    with BaseAPIClient(
        base_url="https://api.example.com",
        transport=transport,
    ) as client:
        with pytest.raises(APIResponseError) as error:
            client.get("/invalid-json")

    assert error.value.status_code == 200
    assert str(error.value) == (
        "La API devolvió una respuesta JSON no válida."
    )


def test_connection_error_raises_api_connection_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(
            "Connection failed",
            request=request,
        )

    transport = httpx.MockTransport(handler)

    with BaseAPIClient(
        base_url="https://api.example.com",
        transport=transport,
    ) as client:
        with pytest.raises(APIConnectionError) as error:
            client.get("/players")

    assert str(error.value) == (
        "No se pudo conectar con la API externa."
    )