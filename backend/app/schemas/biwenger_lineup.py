from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator


Formation = Literal[
    "3-4-3",
    "3-5-2",
    "4-1-4-1",
    "4-2-3-1",
    "4-3-3",
    "4-4-2",
    "5-3-2",
    "5-4-1",
]


class BiwengerLineupRequest(BaseModel):
    league_member_id: int = Field(
        ge=1,
    )

    formation: Formation

    starter_player_ids: list[int] = Field(
        min_length=11,
        max_length=11,
    )

    reserve_player_ids: list[int | None] = Field(
        default_factory=list,
        max_length=4,
    )

    captain_player_id: int | None = Field(
        default=None,
        ge=1,
    )

    striker_player_id: int | None = Field(
        default=None,
        ge=1,
    )

    @model_validator(mode="after")
    def validate_lineup(self) -> "BiwengerLineupRequest":
        starters = self.starter_player_ids
        reserves = [
            player_id
            for player_id in self.reserve_player_ids
            if player_id is not None
        ]

        if any(player_id <= 0 for player_id in starters):
            raise ValueError(
                "Todos los titulares deben tener un ID positivo."
            )

        if any(player_id <= 0 for player_id in reserves):
            raise ValueError(
                "Todos los reservas deben tener un ID positivo."
            )

        if len(set(starters)) != len(starters):
            raise ValueError(
                "No puede haber titulares repetidos."
            )

        if len(set(reserves)) != len(reserves):
            raise ValueError(
                "No puede haber reservas repetidos."
            )

        duplicated = set(starters).intersection(reserves)

        if duplicated:
            raise ValueError(
                "Un jugador no puede ser titular y reserva "
                "al mismo tiempo."
            )

        if (
            self.captain_player_id is not None
            and self.captain_player_id not in starters
        ):
            raise ValueError(
                "El capitán debe formar parte del once titular."
            )

        if (
            self.striker_player_id is not None
            and self.striker_player_id not in starters
        ):
            raise ValueError(
                "El goleador debe formar parte del once titular."
            )

        return self


class BiwengerLineupPlayer(BaseModel):
    player_id: int
    biwenger_id: int
    player_name: str


class BiwengerLineupPreviewResponse(BaseModel):
    league_member_id: int
    formation: Formation
    starters: list[BiwengerLineupPlayer]
    reserves: list[BiwengerLineupPlayer | None]
    captain: BiwengerLineupPlayer | None
    striker: BiwengerLineupPlayer | None
    valid: bool = True


class BiwengerCurrentLineupResponse(BaseModel):
    formation: str | None
    starter_biwenger_ids: list[int]
    reserve_biwenger_ids: list[int | None]
    captain_biwenger_id: int | None
    striker_biwenger_id: int | None
    starter_player_ids: list[int]
    reserve_player_ids: list[int | None]
    captain_player_id: int | None
    striker_player_id: int | None
    raw_lineup: dict


class BiwengerLineupSaveResponse(BaseModel):
    success: bool
    verified: bool
    message: str
    biwenger_response: dict
    current_lineup: BiwengerCurrentLineupResponse | None = None
