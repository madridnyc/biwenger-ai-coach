from typing import Any

import httpx

from app.clients.exceptions import (
    APIConnectionError,
    APIResponseError,
)


class BaseAPIClient:
    def __init__(
        self,
        base_url: str,
        timeout: float = 10.0,
        headers: dict[str, str] | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers=headers,
            transport=transport,
        )

    def request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        try:
            response = self._client.request(
                method=method,
                url=endpoint,
                **kwargs,
            )

            response.raise_for_status()

        except httpx.HTTPStatusError as error:
            raise APIResponseError(
                message=(
                    f"La API respondió con el código "
                    f"{error.response.status_code}."
                ),
                status_code=error.response.status_code,
            ) from error

        except httpx.RequestError as error:
            raise APIConnectionError(
                "No se pudo conectar con la API externa."
            ) from error

        if response.status_code == 204:
            return None

        try:
            return response.json()

        except ValueError as error:
            raise APIResponseError(
                message="La API devolvió una respuesta JSON no válida.",
                status_code=response.status_code,
            ) from error

    def get(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        return self.request(
            "GET",
            endpoint,
            **kwargs,
        )

    def post(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        return self.request(
            "POST",
            endpoint,
            **kwargs,
        )

    def put(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        return self.request(
            "PUT",
            endpoint,
            **kwargs,
        )

    def delete(
        self,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        return self.request(
            "DELETE",
            endpoint,
            **kwargs,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "BaseAPIClient":
        return self

    def __exit__(
        self,
        exc_type: object,
        exc_value: object,
        traceback: object,
    ) -> None:
        self.close()