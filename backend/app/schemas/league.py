from datetime import datetime

from pydantic import BaseModel, ConfigDict


class LeagueCreate(BaseModel):
    name: str
    competition_id: int


class LeagueUpdate(BaseModel):
    name: str | None = None
    competition_id: int | None = None


class LeagueResponse(BaseModel):
    id: int
    name: str
    competition_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)