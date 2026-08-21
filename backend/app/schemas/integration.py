from typing import Literal

from pydantic import BaseModel, EmailStr, Field


ConnectorProvider = Literal[
    "biwenger",
    "openai",
    "telegram",
    "laliga_fantasy",
]


class IntegrationStatusResponse(BaseModel):
    provider: ConnectorProvider
    display_name: str
    mode: Literal["user", "platform", "oauth"]
    operational: bool
    configured: bool
    connected: bool
    status: str
    message: str


class IntegrationListResponse(BaseModel):
    integrations: list[IntegrationStatusResponse]


class BiwengerConnectRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)
    league_id: int | None = Field(default=None, ge=1)


class BiwengerConnectResponse(BaseModel):
    connected: bool
    provider: Literal["biwenger"] = "biwenger"
    league_id: int
    user_id: int
    competition: str
    score_id: int
    available_league_ids: list[int]
    message: str


class DisconnectResponse(BaseModel):
    disconnected: bool
    provider: ConnectorProvider
