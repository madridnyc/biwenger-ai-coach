from pydantic import BaseModel


class SyncResponse(BaseModel):
    competition_id: int
    competitions_created: int
    competitions_updated: int
    teams_created: int
    teams_updated: int
    players_created: int
    players_updated: int