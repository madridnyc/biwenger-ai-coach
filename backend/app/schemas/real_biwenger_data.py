from __future__ import annotations

from pydantic import BaseModel, Field


class RealBiwengerDifficultyMetric(BaseModel):
    value: int = 0
    weight: int = 0


class RealBiwengerFixtureDifficulty(BaseModel):
    rating: int = 50

    form: RealBiwengerDifficultyMetric = Field(
        default_factory=RealBiwengerDifficultyMetric,
    )

    goal_difference: RealBiwengerDifficultyMetric = Field(
        default_factory=RealBiwengerDifficultyMetric,
    )

    home_away: RealBiwengerDifficultyMetric = Field(
        default_factory=RealBiwengerDifficultyMetric,
    )

    standings: RealBiwengerDifficultyMetric = Field(
        default_factory=RealBiwengerDifficultyMetric,
    )


class RealBiwengerFixtureSide(BaseModel):
    team_id: int
    score: int | None = None

    difficulty: RealBiwengerFixtureDifficulty = Field(
        default_factory=RealBiwengerFixtureDifficulty,
    )


class RealBiwengerFixture(BaseModel):
    fixture_id: int

    competition_id: int | None = None
    competition_name: str | None = None
    competition_slug: str | None = None

    external_round_id: int | None = None
    matchday: int | None = None

    starts_at: int | None = None
    status: str = "pending"

    home: RealBiwengerFixtureSide
    away: RealBiwengerFixtureSide

    preview: str | None = None
    summary: str | None = None


class RealBiwengerTeam(BaseModel):
    team_id: int
    name: str
    slug: str | None = None

    logo_url: str | None = None

    next_fixture_ids: list[int] = Field(
        default_factory=list,
    )


class RealBiwengerPlayer(BaseModel):
    player_id: int
    name: str

    team_id: int | None
    team_name: str | None

    photo_url: str | None = None

    position: str

    price: int
    fantasy_price: int = 0
    price_increment: int = 0

    points: int
    previous_season_points: int = 0

    average_points: float
    matches_played: int = 0

    injured: bool
    status: str
    status_info: str | None = None
    status_changed_at: int | None = None

    owner_id: int | None = None

    purchase_price: int | None = None
    purchase_date: int | None = None

    clause: int | None = None
    clause_locked_until: int | None = None

    market_entry_id: int | None = None
    asking_price: int | None = None

    listed_at: int | None = None
    expires_at: int | None = None


class RealBiwengerLeagueMember(BaseModel):
    """
    Representa un participante real de una liga.

    El saldo es opcional porque Biwenger puede no revelar
    el saldo de los mánagers rivales.
    """

    user_id: int
    user_name: str

    account_id: int | None = None

    balance: int | None = None
    total_points: int = 0
    ranking_position: int | None = None

    role: str | None = None
    join_date: int | None = None
    last_access: int | None = None

    is_current_user: bool = False

    squad: list[RealBiwengerPlayer] = Field(
        default_factory=list,
    )

    squad_count: int = 0


class RealBiwengerDataResponse(BaseModel):
    league_id: int
    league_name: str

    user_id: int
    user_name: str
    balance: int

    competition: str
    score_id: int

    current_matchday: int | None = None

    squad_count: int
    market_count: int
    teams_count: int = 0
    fixtures_count: int = 0

    members_count: int = 0
    rivals_count: int = 0

    squad: list[RealBiwengerPlayer]
    market: list[RealBiwengerPlayer]

    members: list[RealBiwengerLeagueMember] = Field(
        default_factory=list,
    )

    teams: list[RealBiwengerTeam] = Field(
        default_factory=list,
    )

    fixtures: list[RealBiwengerFixture] = Field(
        default_factory=list,
    )