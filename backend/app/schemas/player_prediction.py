from pydantic import BaseModel, Field


class PlayerPredictionResponse(BaseModel):
    player_id: int
    player_name: str

    snapshots_count: int
    snapshots_used: int

    current_price: int
    predicted_price: int
    average_price_change: float
    price_direction: str

    current_points: int

    # Se conserva por compatibilidad:
    # proyección acumulada según snapshots.
    predicted_points: int
    average_points_change: float

    # Nueva predicción para el próximo partido.
    next_fixture_points: int = 0

    confidence: float
    injured: bool

    player_score: int = 0
    player_grade: str | None = None

    historical_points_reference: float = 0.0
    position_baseline: float = 0.0

    fixture_context_score: int | None = None
    fixture_context_level: str | None = None
    fixture_adjustment: float = 0.0

    opponent_name: str | None = None
    is_home: bool | None = None

    expected_minutes: int = 0
    starting_probability: float = 0.0

    reasons: list[str] = Field(
        default_factory=list,
    )

    warnings: list[str] = Field(
        default_factory=list,
    )