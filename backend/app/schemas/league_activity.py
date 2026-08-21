from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class LeagueActivitySyncResponse(BaseModel):
    league_member_id: int
    league_id: int

    synchronized_at: datetime

    board_blocks_received: int = 0
    operations_received: int = 0

    events_created: int = 0
    events_existing: int = 0
    events_skipped: int = 0

    winning_bids_created: int = 0
    competing_bids_created: int = 0
    bids_existing: int = 0

    unknown_players: list[int] = Field(
        default_factory=list,
    )

    unknown_members: list[int] = Field(
        default_factory=list,
    )

    profiles_rebuilt: int = 0