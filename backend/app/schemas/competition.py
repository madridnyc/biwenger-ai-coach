from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CompetitionBase(BaseModel):
    name: str
    country: str
    season: str


class CompetitionCreate(CompetitionBase):
    pass


class CompetitionUpdate(BaseModel):
    name: str | None = None
    country: str | None = None
    season: str | None = None


class CompetitionResponse(CompetitionBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)