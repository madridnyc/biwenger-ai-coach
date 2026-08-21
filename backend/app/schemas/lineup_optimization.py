from pydantic import BaseModel

from app.schemas.captain_selection import CaptainCandidate
from app.schemas.lineup_selection import LineupSelectionPlayer


class LineupOptimizationResponse(BaseModel):
    league_member_id: int
    formation: str | None
    exclude_injured: bool

    starting_lineup: list[LineupSelectionPlayer]
    bench: list[LineupSelectionPlayer]

    captain: CaptainCandidate | None

    total_score: int
    average_score: float
    expected_points: int

    complete_lineup: bool
    warnings: list[str]