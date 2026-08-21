from pydantic import BaseModel


class LeagueMemberIntelligence(BaseModel):
    position: int

    league_member_id: int
    user_id: int

    username: str
    team_name: str | None

    balance: int
    squad_value: int
    total_wealth: int

    players_count: int
    injured_players_count: int

    average_score: float
    overall_score: int
    rating: str

    ranking_position: int | None
    total_points: int


class LeagueIntelligenceSummary(BaseModel):
    members_count: int
    players_count: int

    total_squad_value: int
    total_balances: int
    total_wealth: int

    average_squad_score: float
    injured_players_count: int


class LeagueIntelligenceResponse(BaseModel):
    league_id: int
    league_name: str
    current_matchday: int | None

    summary: LeagueIntelligenceSummary

    best_squad: LeagueMemberIntelligence | None
    weakest_squad: LeagueMemberIntelligence | None
    richest_manager: LeagueMemberIntelligence | None
    highest_wealth_manager: LeagueMemberIntelligence | None

    strategic_ranking: list[LeagueMemberIntelligence]