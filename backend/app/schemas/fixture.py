from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FixtureTeamResponse(BaseModel):
    team_id: int
    external_id: int | None
    name: str

    score: int | None
    difficulty_rating: int

    form_value: int
    form_weight: int

    goal_difference_value: int
    goal_difference_weight: int

    home_away_value: int
    home_away_weight: int

    standings_value: int
    standings_weight: int


class FixtureResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    external_id: int

    competition_id: int
    external_competition_id: int | None
    external_round_id: int | None
    matchday: int | None

    starts_at: datetime | None
    status: str

    home: FixtureTeamResponse
    away: FixtureTeamResponse

    preview: str | None
    summary: str | None


class FixtureListResponse(BaseModel):
    total: int
    limit: int
    offset: int

    fixtures: list[FixtureResponse] = Field(
        default_factory=list,
    )