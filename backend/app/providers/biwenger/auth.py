from typing import Any

from app.providers.biwenger.client import BiwengerClient


class BiwengerAuthProvider:
    def __init__(
        self,
        email: str,
        password: str,
    ) -> None:
        self.email = email
        self.password = password

    def authenticate(self) -> dict[str, Any]:
        with BiwengerClient(
            email=self.email,
            password=self.password,
        ) as client:
            client.login()
            return client.get_account()