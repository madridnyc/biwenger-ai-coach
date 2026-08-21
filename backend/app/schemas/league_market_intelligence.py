from typing import Literal

from pydantic import BaseModel


MarketPressureLevel = Literal[
    "low",
    "medium",
    "high",
    "critical",
]

BidThreatLevel = Literal[
    "low",
    "medium",
    "high",
    "critical",
]


class ProbableBidder(BaseModel):
    league_member_id: int
    username: str
    team_name: str | None

    balance: int
    can_afford: bool
    positional_need: bool
    current_players_in_position: int

    profile_type: str
    profile_confidence: float

    aggressiveness: float
    activity_level: float
    spending_index: float
    liquidity_index: float
    risk_index: float

    bid_probability: float
    threat_level: BidThreatLevel
    probable_maximum_bid: int

    explanation: str


class MarketPlayerIntelligence(BaseModel):
    market_player_id: int
    player_id: int
    player_name: str
    position: str

    asking_price: int
    seller_member_id: int | None

    affordable_managers_count: int
    interested_managers_count: int
    high_threat_bidders_count: int
    critical_threat_bidders_count: int

    pressure_level: MarketPressureLevel
    urgency_score: float

    recommendation: str
    probable_bidders: list[ProbableBidder]


class LeagueMarketIntelligenceSummary(BaseModel):
    active_market_players: int
    high_pressure_players: int
    critical_pressure_players: int
    average_competitors: float
    average_high_threat_bidders: float


class LeagueMarketIntelligenceResponse(BaseModel):
    league_id: int
    league_name: str

    summary: LeagueMarketIntelligenceSummary
    market_players: list[MarketPlayerIntelligence]