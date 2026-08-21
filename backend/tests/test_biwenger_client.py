import httpx

from app.clients.biwenger import BiwengerClient


def test_biwenger_client_sends_default_headers():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["accept"] == "application/json"
        assert (
            request.headers["user-agent"]
            == "biwenger-ai-coach/1.0"
        )

        return httpx.Response(
            status_code=200,
            json={"status": "ok"},
        )

    transport = httpx.MockTransport(handler)

    with BiwengerClient(
        base_url="https://example.com",
        transport=transport,
    ) as client:
        result = client.get_data("/test")

    assert result == {"status": "ok"}


def test_biwenger_client_sends_token():
    def handler(request: httpx.Request) -> httpx.Response:
        assert (
            request.headers["authorization"]
            == "Bearer test-token"
        )

        return httpx.Response(
            status_code=200,
            json={"authenticated": True},
        )

    transport = httpx.MockTransport(handler)

    with BiwengerClient(
        base_url="https://example.com",
        token="test-token",
        transport=transport,
    ) as client:
        result = client.get_data("/private")

    assert result == {"authenticated": True}


def test_set_token_adds_authorization_header():
    def handler(request: httpx.Request) -> httpx.Response:
        assert (
            request.headers["authorization"]
            == "Bearer new-token"
        )

        return httpx.Response(
            status_code=200,
            json={"authenticated": True},
        )

    transport = httpx.MockTransport(handler)

    with BiwengerClient(
        base_url="https://example.com",
        transport=transport,
    ) as client:
        client.set_token("new-token")

        result = client.get_data("/private")

    assert client.token == "new-token"
    assert result == {"authenticated": True}


def test_clear_token_removes_authorization_header():
    def handler(request: httpx.Request) -> httpx.Response:
        assert "authorization" not in request.headers

        return httpx.Response(
            status_code=200,
            json={"authenticated": False},
        )

    transport = httpx.MockTransport(handler)

    with BiwengerClient(
        base_url="https://example.com",
        token="test-token",
        transport=transport,
    ) as client:
        client.clear_token()

        result = client.get_data("/public")

    assert client.token is None
    assert result == {"authenticated": False}


def test_post_data_sends_json():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/action"

        return httpx.Response(
            status_code=200,
            json={"success": True},
        )

    transport = httpx.MockTransport(handler)

    with BiwengerClient(
        base_url="https://example.com",
        transport=transport,
    ) as client:
        result = client.post_data(
            "/action",
            json={"value": 1},
        )

    assert result == {"success": True}