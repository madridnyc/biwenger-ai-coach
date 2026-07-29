from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class CompetitionData:
    name: str
    country: str
    season: str


@dataclass(frozen=True)
class TeamData:
    external_id: int
    name: str
    short_name: str | None
    country: str | None
    logo_url: str | None


@dataclass(frozen=True)
class PlayerData:
    external_id: int
    name: str
    team_external_id: int
    position: str
    price: int
    points: int
    average_points: float
    injured: bool
    status: str


@dataclass(frozen=True)
class ProviderData:
    competition: CompetitionData
    teams: list[TeamData]
    players: list[PlayerData]


class BiwengerProvider(Protocol):
    def fetch_data(self) -> ProviderData:
        """Obtiene los datos necesarios para la sincronización."""
        ...