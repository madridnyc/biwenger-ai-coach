from typing import Any

import httpx

from app.config.settings import settings


class BiwengerAuthenticationError(Exception):
    """Error al iniciar sesión en Biwenger."""


class BiwengerRequestError(Exception):
    """Error al comunicarse con Biwenger."""


class BiwengerClient:
    BASE_URL = "https://biwenger.as.com/api/v2"

    def __init__(
        self,
        email: str,
        password: str,
        timeout: float = 20.0,
    ) -> None:
        self.email = email
        self.password = password
        self.client = httpx.Client(
            base_url=self.BASE_URL,
            timeout=timeout,
            headers={
                "Accept": "application/json",
                "User-Agent": "Biwenger-AI-Coach/0.1",
            },
        )

    def close(self) -> None:
        self.client.close()

    def login(self) -> dict[str, Any]:
        response = self.client.post(
            "/auth/login",
            json={
                "email": self.email,
                "password": self.password,
            },
        )

        if response.status_code in {401, 403}:
            raise BiwengerAuthenticationError(
                "Las credenciales de Biwenger no son válidas."
            )

        if response.is_error:
            raise BiwengerRequestError(
                f"Error de Biwenger: HTTP {response.status_code}"
            )

        data = response.json()

        token = (
            data.get("token")
            or data.get("access_token")
            or data.get("data", {}).get("token")
        )

        if not token:
            raise BiwengerAuthenticationError(
                "Biwenger no devolvió un token de autenticación."
            )

        self.client.headers.update(
            {
                "Authorization": f"Bearer {token}",
            }
        )

        return data


def create_biwenger_client() -> BiwengerClient:
    if not settings.BIWENGER_EMAIL:
        raise BiwengerAuthenticationError(
            "Falta BIWENGER_EMAIL en el archivo .env."
        )

    if not settings.BIWENGER_PASSWORD:
        raise BiwengerAuthenticationError(
            "Falta BIWENGER_PASSWORD en el archivo .env."
        )

    return BiwengerClient(
        email=settings.BIWENGER_EMAIL,
        password=settings.BIWENGER_PASSWORD,
    )