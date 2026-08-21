from pydantic import BaseModel, Field


class CaptainCandidate(BaseModel):
    squad_player_id: int
    player_id: int
    player_name: str
    position: str

    photo_url: str | None = None

    team_name: str | None = None
    team_logo_url: str | None = None

    captain_score: float

    player_score: int

    # Predicción acumulada histórica.
    # Se conserva por compatibilidad.
    predicted_points: int

    # Predicción específica para el próximo partido.
    next_fixture_points: int = 0

    current_average_points: float
    prediction_confidence: float

    expected_minutes: int = 0
    starting_probability: float = 0.0

    fixture_context_score: int | None = None
    fixture_context_level: str | None = None
    fixture_adjustment: float = 0.0

    opponent_name: str | None = None
    is_home: bool | None = None

    reasons: list[str] = Field(
        default_factory=list,
    )


class CaptainSelectionResponse(BaseModel):
    league_member_id: int
    formation: str | None
    candidates_count: int

    captain: CaptainCandidate | None

    alternatives: list[
        CaptainCandidate
    ] = Field(
        default_factory=list,
    )