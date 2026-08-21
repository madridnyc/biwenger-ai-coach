from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.captain_selection import (
    CaptainCandidate,
)
from app.schemas.lineup_selection import (
    LineupSelectionPlayer,
)
from app.schemas.player_decision_aggregation import (
    AggregatedPlayerDecision,
)
from app.schemas.squad_strategy_summary import (
    SquadStrategySummaryResponse,
)
from app.schemas.transfer_simulation import (
    TransferSimulationResponse,
)


class GoalscorerCandidate(BaseModel):
    squad_player_id: int
    player_id: int
    player_name: str
    position: str

    photo_url: str | None = None

    team_name: str | None = None
    team_logo_url: str | None = None

    goalscorer_score: float

    player_score: int

    # Se conserva por compatibilidad:
    # proyección acumulada de puntos.
    predicted_points: int

    # Predicción específica del próximo partido.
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


class CoachPlanResponse(BaseModel):
    league_member_id: int
    generated_at: datetime

    formation: str | None
    complete_lineup: bool

    starting_lineup: list[
        LineupSelectionPlayer
    ]

    bench: list[
        LineupSelectionPlayer
    ]

    captain: CaptainCandidate | None
    goalscorer: GoalscorerCandidate | None

    expected_points: int
    lineup_score: int
    lineup_average_score: float

    recommended_transfers: list[
        TransferSimulationResponse
    ]

    recommended_sales: list[
        LineupSelectionPlayer
    ]

    strategic_decisions: list[
        AggregatedPlayerDecision
    ] = Field(
        default_factory=list,
    )

    strategic_decisions_count: int = 0
    strategic_confidence: float = 0.0

    strategy_summary: (
        SquadStrategySummaryResponse | None
    ) = None

    confidence: float

    warnings: list[str]