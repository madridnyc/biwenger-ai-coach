from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from app.config.settings import settings


class CredentialDecryptionError(ValueError):
    """Raised when persisted connector credentials cannot be decrypted."""


def _fernet_key(secret: str) -> bytes:
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest)


class CredentialCipher:
    def __init__(self, secret: str | None = None) -> None:
        effective_secret = (
            secret
            or settings.CREDENTIAL_ENCRYPTION_KEY
            or settings.JWT_SECRET_KEY
        )
        self._fernet = Fernet(_fernet_key(effective_secret))

    def encrypt(self, payload: dict[str, Any]) -> str:
        serialized = json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        return self._fernet.encrypt(serialized).decode("ascii")

    def decrypt(self, token: str) -> dict[str, Any]:
        try:
            decrypted = self._fernet.decrypt(token.encode("ascii"))
            payload = json.loads(decrypted.decode("utf-8"))
        except (InvalidToken, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise CredentialDecryptionError(
                "No se pudieron descifrar las credenciales del conector."
            ) from error

        if not isinstance(payload, dict):
            raise CredentialDecryptionError(
                "El formato de las credenciales del conector no es válido."
            )

        return payload
