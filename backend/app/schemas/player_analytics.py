from pydantic import BaseModel


class PlayerAnalyticsResponse(BaseModel):
    player_id: int
    player_name: str

    current_price: int
    previous_price: int | None

    price_change: int | None
    price_change_percentage: float | None

    highest_price: int
    lowest_price: int

    price_change_total: int | None
    price_change_total_percentage: float | None

    # Datos oficiales de la temporada actual
    current_points: int
    current_average_points: float
    matches_played: int = 0

    # Datos de respaldo para pretemporada e inicio de curso
    previous_season_points: int = 0
    price_increment: int = 0

    # Métricas efectivas utilizadas por el motor
    effective_points: float = 0.0
    effective_average_points: float = 0.0
    effective_points_per_million: float = 0.0

    # Conservamos el campo original por compatibilidad
    points_per_million: float

    trend: str
    data_phase: str = "current_season"
    data_confidence: float = 1.0

    status: str = "ok"
    status_info: str | None = None

    snapshots_count: int