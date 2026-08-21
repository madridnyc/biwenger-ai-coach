from typing import Any

from app.config.settings import settings
from app.providers.biwenger.auth import BiwengerAuthProvider
from app.providers.biwenger.client import BiwengerAuthenticationError


class BiwengerAuthService:
    def authenticate(self) -> dict[str, Any]:
        response = self._get_account_response()

        account = response.get("data", {}).get("account")

        if not isinstance(account, dict):
            raise BiwengerAuthenticationError(
                "La respuesta de Biwenger no contiene los datos de la cuenta."
            )

        return {
            "authenticated": True,
            "account": account,
        }

    def get_account_structure(self) -> dict[str, Any]:
        response = self._get_account_response()

        return self._describe_structure(response)

    def _get_account_response(self) -> dict[str, Any]:
        if not settings.BIWENGER_EMAIL:
            raise BiwengerAuthenticationError(
                "Falta BIWENGER_EMAIL en backend/.env."
            )

        if not settings.BIWENGER_PASSWORD:
            raise BiwengerAuthenticationError(
                "Falta BIWENGER_PASSWORD en backend/.env."
            )

        provider = BiwengerAuthProvider(
            email=settings.BIWENGER_EMAIL,
            password=settings.BIWENGER_PASSWORD,
        )

        return provider.authenticate()

    @classmethod
    def _describe_structure(
        cls,
        value: Any,
        depth: int = 0,
        max_depth: int = 4,
    ) -> Any:
        if depth >= max_depth:
            return type(value).__name__

        if isinstance(value, dict):
            return {
                key: cls._describe_structure(
                    item,
                    depth + 1,
                    max_depth,
                )
                for key, item in value.items()
            }

        if isinstance(value, list):
            if not value:
                return []

            return [
                cls._describe_structure(
                    value[0],
                    depth + 1,
                    max_depth,
                )
            ]

        return type(value).__name__