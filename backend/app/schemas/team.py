from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TeamCreate(BaseModel):
    external_id: int | None = None
    name: str
    short_name: str | None = None
    country: str | None = None
    logo_url: str | None = None
    competition_id: int


class TeamUpdate(BaseModel):
    external_id: int | None = None
    name: str | None = None
    short_name: str | None = None
    country: str | None = None
    logo_url: str | None = None
    competition_id: int | None = None


class TeamResponse(BaseModel):
    id: int
    external_id: int | None
    name: str
    short_name: str | None
    country: str | None
    logo_url: str | None
    competition_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)