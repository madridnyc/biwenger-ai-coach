from __future__ import annotations

from typing import TypedDict

from sqlalchemy.orm import Session

from app.models.player import Player
from app.schemas.player_ranking import (
    PlayerRankingItem,
    PlayerRankingResponse,
)
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)


class RankedPlayerData(TypedDict):
    player_id: int
    player_name: str
    score: int
    grade: str
    confidence: float
    data_phase: str
    action: str
    recommendation_level: str


class PlayerRankingService:
    def __init__(self) -> None:
        self.score_service = PlayerScoreService()

    def get_player_ranking(
        self,
        db: Session,
        limit: int = 10,
        action: str | None = None,
    ) -> PlayerRankingResponse:
        players = (
            db.query(Player)
            .order_by(Player.id.asc())
            .all()
        )

        ranked_players: list[RankedPlayerData] = []

        for player in players:
            player_score = (
                self.score_service.get_player_score(
                    db=db,
                    player_id=player.id,
                )
            )

            if player_score is None:
                continue

            if (
                action is not None
                and player_score.action != action
            ):
                continue

            ranked_players.append(
                RankedPlayerData(
                    player_id=player_score.player_id,
                    player_name=player_score.player_name,
                    score=player_score.score,
                    grade=player_score.grade,
                    confidence=player_score.confidence,
                    data_phase=player_score.data_phase,
                    action=player_score.action,
                    recommendation_level=(
                        player_score.recommendation_level
                    ),
                )
            )

        ranked_players.sort(
            key=lambda item: (
                -item["score"],
                -item["confidence"],
                item["player_name"].lower(),
            )
        )

        total = len(ranked_players)

        ranking_items = [
            PlayerRankingItem(
                position=index,
                player_id=item["player_id"],
                player_name=item["player_name"],
                score=item["score"],
                grade=item["grade"],
                confidence=item["confidence"],
                data_phase=item["data_phase"],
                action=item["action"],
                recommendation_level=(
                    item["recommendation_level"]
                ),
            )
            for index, item in enumerate(
                ranked_players[:limit],
                start=1,
            )
        ]

        return PlayerRankingResponse(
            total=total,
            limit=limit,
            action_filter=action,
            players=ranking_items,
        )