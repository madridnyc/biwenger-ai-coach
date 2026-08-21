from __future__ import annotations

from pydantic import BaseModel


class RealBiwengerSyncResponse(BaseModel):
    competition_id: int
    league_id: int
    user_id: int
    league_member_id: int

    competition_created: bool
    league_created: bool
    user_created: bool
    league_member_created: bool

    teams_created: int
    teams_updated: int

    fixtures_created: int
    fixtures_updated: int
    fixtures_skipped: int

    players_created: int
    players_updated: int

    squad_players_created: int
    squad_players_updated: int
    squad_players_removed: int

    market_players_created: int
    market_players_updated: int
    market_players_expired: int

    snapshots_created: int

    members_created: int = 0
    members_updated: int = 0

    rival_users_created: int = 0
    rival_users_updated: int = 0

    rival_squads_synced: int = 0

    rival_squad_players_created: int = 0
    rival_squad_players_updated: int = 0
    rival_squad_players_removed: int = 0

    balance: int
    squad_count: int
    market_count: int
    teams_count: int
    fixtures_count: int

    members_count: int = 0
    rivals_count: int = 0