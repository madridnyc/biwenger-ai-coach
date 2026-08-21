from pydantic import BaseModel


class SquadPlayerAnalysis(BaseModel):
    squad_player_id: int
    player_id: int
    player_name: str
    position: str

    current_value: int
    score: int
    grade: str
    action: str

    injured: bool
    is_captain: bool
    is_transferable: bool


class SquadAnalysisResponse(BaseModel):
    league_member_id: int
    team_name: str | None

    balance: int
    squad_value: int
    total_wealth: int

    players_count: int
    injured_players_count: int

    average_score: float
    overall_score: int

    position_distribution: dict[str, int]

    captain: SquadPlayerAnalysis | None

    best_players: list[SquadPlayerAnalysis]
    worst_players: list[SquadPlayerAnalysis]
    recommended_sales: list[SquadPlayerAnalysis]

    strengths: list[str]
    weaknesses: list[str]