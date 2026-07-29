from pydantic import BaseModel, ConfigDict


class PlayerBase(BaseModel):
    name: str
    team: str
    position: str
    price: int
    points: int = 0
    average_points: float = 0.0
    injured: bool = False


class PlayerCreate(PlayerBase):
    biwenger_id: int | None = None
    status: str = "ok"


class PlayerUpdate(BaseModel):
    biwenger_id: int | None = None
    name: str | None = None
    team: str | None = None
    position: str | None = None
    price: int | None = None
    points: int | None = None
    average_points: float | None = None
    injured: bool | None = None
    status: str | None = None


class PlayerResponse(PlayerBase):
    id: int
    biwenger_id: int | None = None
    status: str

    model_config = ConfigDict(from_attributes=True)