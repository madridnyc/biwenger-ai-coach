from pydantic import BaseModel

from app.schemas.lineup_selection import LineupSelectionPlayer


class FormationCandidate(BaseModel):
    formation: str
    defenders: int
    midfielders: int
    forwards: int

    viable: bool
    total_score: int
    average_score: float

    selected_players: list[LineupSelectionPlayer]


class FormationOptimizationResponse(BaseModel):
    league_member_id: int
    exclude_injured: bool

    selected_formation: str | None
    total_score: int
    average_score: float

    starting_lineup: list[LineupSelectionPlayer]
    bench: list[LineupSelectionPlayer]

    evaluated_formations: list[FormationCandidate]