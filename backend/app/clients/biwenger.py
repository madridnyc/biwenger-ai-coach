from typing import Any

import httpx

from app.clients.base import BaseAPIClient


class BiwengerClient:
    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        timeout: float = 10.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        headers = {
            "Accept": "application/json",
            "User-Agent": "biwenger-ai-coach/1.0",
        }

        if token:
            headers["Authorization"] = f"Bearer {token}"

        self._client = BaseAPIClient(
            base_url=base_url,
            timeout=timeout,
            headers=headers,
            transport=transport,
        )

        self._token = token

    @property
    def token(self) -> str | None:
        return self._token

    def set_token(self, token: str) -> None:
        self._token = token
        self._client._client.headers["Authorization"] = (
            f"Bearer {token}"
        )

    def clear_token(self) -> None:
        self._token = None
        self._client._client.headers.pop(
            "Authorization",
            None,
        )

    def get_data(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        return self._client.get(
            endpoint,
            **kwargs,
        )

    def post_data(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        return self._client.post(
            endpoint,
            **kwargs,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "BiwengerClient":
        return self

    def __exit__(
        self,
        exc_type: object,
        exc_value: object,
        traceback: object,
    ) -> None:
        self.close()