from pydantic import BaseModel, Field


class PlayerRoleResponse(BaseModel):
    player_id: int
    player_name: str
    position: str

    primary_role: str
    primary_role_name: str

    secondary_role: str | None = None
    secondary_role_name: str | None = None

    attack_rating: int
    defense_rating: int
    creation_rating: int
    reliability_rating: int

    goal_probability: float
    assist_probability: float
    clean_sheet_probability: float
    card_risk: float
    rotation_risk: float

    expected_minutes: int
    starting_probability: float
    confidence: float

    reasons: list[str] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )