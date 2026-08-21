from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.ai_coach import router as ai_coach_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.auth import router as auth_router
from app.api.v1.biwenger_lineups import router as biwenger_lineups_router
from app.api.v1.captain_selection import router as captain_selection_router
from app.api.v1.coach import router as coach_router
from app.api.v1.competitions import router as competitions_router
from app.api.v1.fixtures import router as fixtures_router
from app.api.v1.football_intelligence import router as football_intelligence_router
from app.api.v1.formation_optimizations import router as formation_optimizations_router
from app.api.v1.health import router as health_router
from app.api.v1.integrations import router as integrations_router
from app.api.v1.league_activity import router as league_activity_router
from app.api.v1.league_intelligence import router as league_intelligence_router
from app.api.v1.league_market_intelligence import (
    router as league_market_intelligence_router,
)
from app.api.v1.leagues import router as leagues_router
from app.api.v1.lineup_optimizations import router as lineup_optimizations_router
from app.api.v1.lineup_selection import router as lineup_selection_router
from app.api.v1.player_decisions import router as player_decisions_router
from app.api.v1.player_predictions import router as player_predictions_router
from app.api.v1.player_roles import router as player_roles_router
from app.api.v1.player_scores import router as player_scores_router
from app.api.v1.players import router as players_router
from app.api.v1.proactive_coach import router as proactive_coach_router
from app.api.v1.rankings import router as rankings_router
from app.api.v1.recommendations import router as recommendations_router
from app.api.v1.squads import router as squads_router
from app.api.v1.sync import router as sync_router
from app.api.v1.system import router as system_router
from app.api.v1.teams import router as teams_router
from app.api.v1.transfer_optimizations import router as transfer_optimizations_router
from app.api.v1.transfer_simulations import router as transfer_simulations_router
from app.config.settings import settings
from app.api.dependencies.auth import get_current_user


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    root_path=settings.ROOT_PATH,
)

cors_origins = [
    origin.strip()
    for origin in settings.CORS_ORIGINS.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

public_routers = (
    health_router,
    system_router,
    auth_router,
)

protected_routers = (
    integrations_router,
    players_router,
    competitions_router,
    leagues_router,
    teams_router,
    sync_router,
    analytics_router,
    rankings_router,
    recommendations_router,
    player_predictions_router,
    player_scores_router,
    player_roles_router,
    squads_router,
    lineup_selection_router,
    formation_optimizations_router,
    lineup_optimizations_router,
    captain_selection_router,
    transfer_optimizations_router,
    transfer_simulations_router,
    football_intelligence_router,
    league_intelligence_router,
    league_market_intelligence_router,
    league_activity_router,
    fixtures_router,
    coach_router,
    proactive_coach_router,
    ai_coach_router,
    biwenger_lineups_router,
    player_decisions_router,
)

for router in public_routers:
    app.include_router(router)

for router in protected_routers:
    app.include_router(
        router,
        dependencies=[Depends(get_current_user)],
    )


@app.get("/", tags=["Root"])
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online",
    }
