from __future__ import annotations

from sqlalchemy.orm import Session

from app.schemas.recommendation_engine import (
    RecommendationEngineResponse,
    RecommendationMetric,
)
from app.services.analytics import PlayerAnalyticsService
from app.services.scoring.action_classifier import (
    ActionClassifier,
)
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)


class RecommendationEngineService:
    def __init__(self) -> None:
        self.analytics_service = PlayerAnalyticsService()
        self.score_service = PlayerScoreService()

    def get_player_recommendation(
        self,
        db: Session,
        player_id: int,
    ) -> RecommendationEngineResponse | None:
        analytics = (
            self.analytics_service.get_player_analytics(
                db=db,
                player_id=player_id,
            )
        )

        if analytics is None:
            return None

        player_score = (
            self.score_service.get_player_score(
                db=db,
                player_id=player_id,
            )
        )

        if player_score is None:
            return None

        reasons = [
            component.reason
            for component in player_score.components
        ]

        summary = ActionClassifier.describe_level(
            player_score.score
        )

        return RecommendationEngineResponse(
            player_id=analytics.player_id,
            player_name=analytics.player_name,
            action=player_score.action,
            recommendation_level=(
                player_score.recommendation_level
            ),
            score=player_score.score,
            grade=player_score.grade,
            confidence=player_score.confidence,
            data_phase=player_score.data_phase,
            summary=summary,
            reasons=reasons,
            metrics=[
                RecommendationMetric(
                    name="grade",
                    value=player_score.grade,
                ),
                RecommendationMetric(
                    name="recommendation_level",
                    value=(
                        player_score.recommendation_level
                    ),
                ),
                RecommendationMetric(
                    name="data_phase",
                    value=player_score.data_phase,
                ),
                RecommendationMetric(
                    name="data_confidence",
                    value=analytics.data_confidence,
                ),
                RecommendationMetric(
                    name="current_price",
                    value=analytics.current_price,
                ),
                RecommendationMetric(
                    name="previous_price",
                    value=analytics.previous_price,
                ),
                RecommendationMetric(
                    name="highest_price",
                    value=analytics.highest_price,
                ),
                RecommendationMetric(
                    name="lowest_price",
                    value=analytics.lowest_price,
                ),
                RecommendationMetric(
                    name="price_increment",
                    value=analytics.price_increment,
                ),
                RecommendationMetric(
                    name="price_change_percentage",
                    value=(
                        analytics.price_change_percentage
                    ),
                ),
                RecommendationMetric(
                    name="price_change_total_percentage",
                    value=(
                        analytics
                        .price_change_total_percentage
                    ),
                ),
                RecommendationMetric(
                    name="current_points",
                    value=analytics.current_points,
                ),
                RecommendationMetric(
                    name="previous_season_points",
                    value=(
                        analytics.previous_season_points
                    ),
                ),
                RecommendationMetric(
                    name="effective_points",
                    value=analytics.effective_points,
                ),
                RecommendationMetric(
                    name="current_average_points",
                    value=(
                        analytics.current_average_points
                    ),
                ),
                RecommendationMetric(
                    name="effective_average_points",
                    value=(
                        analytics
                        .effective_average_points
                    ),
                ),
                RecommendationMetric(
                    name="points_per_million",
                    value=analytics.points_per_million,
                ),
                RecommendationMetric(
                    name="effective_points_per_million",
                    value=(
                        analytics
                        .effective_points_per_million
                    ),
                ),
                RecommendationMetric(
                    name="matches_played",
                    value=analytics.matches_played,
                ),
                RecommendationMetric(
                    name="trend",
                    value=analytics.trend,
                ),
                RecommendationMetric(
                    name="status",
                    value=analytics.status,
                ),
                RecommendationMetric(
                    name="status_info",
                    value=analytics.status_info,
                ),
                RecommendationMetric(
                    name="snapshots_count",
                    value=analytics.snapshots_count,
                ),
            ],
        )