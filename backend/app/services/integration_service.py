from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.config.settings import settings
from app.connectors import ConnectorRegistry
from app.core.credentials import CredentialCipher
from app.models.external_connection import ExternalConnection
from app.models.user import User
from app.providers.biwenger import BiwengerClient
from app.schemas.integration import (
    BiwengerConnectRequest,
    BiwengerConnectResponse,
    IntegrationListResponse,
    IntegrationStatusResponse,
)
from app.services.biwenger.context import resolve_biwenger_context


class IntegrationNotConnectedError(ValueError):
    pass


class IntegrationService:
    BIWENGER = "biwenger"

    def __init__(self, cipher: CredentialCipher | None = None) -> None:
        self.cipher = cipher or CredentialCipher()

    def list_for_user(
        self,
        db: Session,
        *,
        user: User,
    ) -> IntegrationListResponse:
        connections = {
            connection.provider: connection
            for connection in (
                db.query(ExternalConnection)
                .filter(ExternalConnection.user_id == user.id)
                .all()
            )
        }

        return IntegrationListResponse(
            integrations=[
                IntegrationStatusResponse(
                    provider=definition.provider,  # type: ignore[arg-type]
                    display_name=definition.display_name,
                    mode=definition.mode,  # type: ignore[arg-type]
                    operational=definition.operational,
                    configured=definition.configured,
                    connected=(
                        definition.provider in connections
                        and connections[definition.provider].status
                        == "connected"
                    ),
                    status=(
                        connections[definition.provider].status
                        if definition.provider in connections
                        else (
                            "configured"
                            if definition.configured
                            else "pending_configuration"
                        )
                    ),
                    message=(
                        connections[definition.provider].error_message
                        or definition.message
                        if definition.provider in connections
                        else definition.message
                    ),
                )
                for definition in ConnectorRegistry.definitions()
            ]
        )

    def connect_biwenger(
        self,
        db: Session,
        *,
        user: User,
        request: BiwengerConnectRequest,
    ) -> BiwengerConnectResponse:
        email = str(request.email).strip().lower()

        with BiwengerClient(email=email, password=request.password) as client:
            client.login()
            account_response = client.get_account()

        context = resolve_biwenger_context(
            account_response,
            preferred_league_id=request.league_id,
            default_competition=settings.BIWENGER_COMPETITION,
            default_score_id=settings.BIWENGER_SCORE_ID,
        )
        available_leagues = context.pop("available_leagues")

        connection = self.get_connection(
            db,
            user_id=user.id,
            provider=self.BIWENGER,
        )
        if connection is None:
            connection = ExternalConnection(
                user_id=user.id,
                provider=self.BIWENGER,
            )
            db.add(connection)

        connection.status = "connected"
        connection.external_account_id = str(context["user_id"])
        connection.encrypted_credentials = self.cipher.encrypt(
            {"email": email, "password": request.password}
        )
        connection.config_data = context
        connection.error_message = None
        connection.last_validated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(connection)

        return BiwengerConnectResponse(
            connected=True,
            league_id=context["league_id"],
            user_id=context["user_id"],
            competition=context["competition"],
            score_id=context["score_id"],
            available_league_ids=[
                league["league_id"] for league in available_leagues
            ],
            message="Cuenta de Biwenger conectada y validada correctamente.",
        )

    def disconnect(
        self,
        db: Session,
        *,
        user: User,
        provider: str,
    ) -> bool:
        connection = self.get_connection(
            db,
            user_id=user.id,
            provider=provider,
        )
        if connection is None:
            return False
        db.delete(connection)
        db.commit()
        return True

    def get_biwenger_context(
        self,
        db: Session,
        *,
        user: User,
    ) -> dict[str, Any]:
        connection = self.get_connection(
            db,
            user_id=user.id,
            provider=self.BIWENGER,
        )
        if (
            connection is None
            or connection.status != "connected"
            or not connection.encrypted_credentials
        ):
            raise IntegrationNotConnectedError(
                "Conecta tu cuenta de Biwenger antes de continuar."
            )

        credentials = self.cipher.decrypt(connection.encrypted_credentials)
        email = credentials.get("email")
        password = credentials.get("password")
        config = connection.config_data or {}
        if not isinstance(email, str) or not isinstance(password, str):
            raise IntegrationNotConnectedError(
                "Las credenciales guardadas de Biwenger no son válidas."
            )

        return {
            "email": email,
            "password": password,
            "user_id": int(config["user_id"]),
            "league_id": int(config["league_id"]),
            "competition": str(config.get("competition") or "la-liga"),
            "score_id": int(config.get("score_id") or 5),
        }

    @staticmethod
    def get_connection(
        db: Session,
        *,
        user_id: int,
        provider: str,
    ) -> ExternalConnection | None:
        return (
            db.query(ExternalConnection)
            .filter(
                ExternalConnection.user_id == user_id,
                ExternalConnection.provider == provider,
            )
            .first()
        )
