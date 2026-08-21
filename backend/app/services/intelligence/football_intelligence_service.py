from sqlalchemy.orm import Session

from app.models.league_member import LeagueMember
from app.models.squad_player import SquadPlayer
from app.schemas.football_intelligence import (
    FootballIntelligenceResponse,
    FootballIntelligenceSummary,
)
from app.schemas.player_prediction import PlayerPredictionResponse
from app.services.decision import TransferOptimizer
from app.services.prediction import PlayerPredictionService
from app.services.squad import SquadAnalysisService


class FootballIntelligenceService:
    def __init__(self) -> None:
        self.squad_analysis_service = SquadAnalysisService()
        self.prediction_service = PlayerPredictionService()
        self.transfer_optimizer = TransferOptimizer()

    def get_intelligence(
        self,
        db: Session,
        *,
        league_member_id: int,
        transfer_limit: int = 5,
        same_position_only: bool = True,
    ) -> FootballIntelligenceResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        squad_analysis = (
            self.squad_analysis_service.get_squad_analysis(
                db=db,
                league_member_id=league_member_id,
            )
        )

        if squad_analysis is None:
            return None

        transfer_optimization = (
            self.transfer_optimizer.optimize(
                db=db,
                league_member_id=league_member_id,
                limit=transfer_limit,
                same_position_only=same_position_only,
            )
        )

        if transfer_optimization is None:
            return None

        squad_players = (
            db.query(SquadPlayer)
            .filter(
                SquadPlayer.league_member_id
                == league_member_id
            )
            .order_by(SquadPlayer.id.asc())
            .all()
        )

        predictions: list[PlayerPredictionResponse] = []

        for squad_player in squad_players:
            prediction = self.prediction_service.predict_player(
                db=db,
                player_id=squad_player.player_id,
            )

            if prediction is not None:
                predictions.append(prediction)

        summary = self._build_summary(
            overall_score=squad_analysis.overall_score,
            predictions=predictions,
            injured_players=(
                squad_analysis.injured_players_count
            ),
            recommended_transfers_count=len(
                transfer_optimization.recommendations
            ),
        )

        return FootballIntelligenceResponse(
            league_member_id=league_member.id,
            squad_analysis=squad_analysis,
            transfer_optimization=transfer_optimization,
            player_predictions=predictions,
            summary=summary,
        )

    def _build_summary(
        self,
        *,
        overall_score: int,
        predictions: list[PlayerPredictionResponse],
        injured_players: int,
        recommended_transfers_count: int,
    ) -> FootballIntelligenceSummary:
        rising_players = sum(
            prediction.price_direction == "rising"
            for prediction in predictions
        )

        falling_players = sum(
            prediction.price_direction == "falling"
            for prediction in predictions
        )

        confidence = self._calculate_confidence(
            predictions
        )

        return FootballIntelligenceSummary(
            overall_rating=self._calculate_rating(
                overall_score
            ),
            status=self._calculate_status(
                overall_score
            ),
            confidence=confidence,
            players_analyzed=len(predictions),
            rising_players=rising_players,
            falling_players=falling_players,
            injured_players=injured_players,
            recommended_transfers_count=(
                recommended_transfers_count
            ),
        )

    @staticmethod
    def _calculate_rating(
        overall_score: int,
    ) -> str:
        if overall_score >= 90:
            return "A+"

        if overall_score >= 80:
            return "A"

        if overall_score >= 70:
            return "B"

        if overall_score >= 60:
            return "C"

        if overall_score >= 50:
            return "D"

        return "E"

    @staticmethod
    def _calculate_status(
        overall_score: int,
    ) -> str:
        if overall_score >= 80:
            return "excellent"

        if overall_score >= 70:
            return "strong"

        if overall_score >= 50:
            return "balanced"

        if overall_score >= 40:
            return "needs_improvement"

        return "critical"

    @staticmethod
    def _calculate_confidence(
        predictions: list[PlayerPredictionResponse],
    ) -> float:
        if not predictions:
            return 0.0

        total_confidence = sum(
            prediction.confidence
            for prediction in predictions
        )

        return round(
            total_confidence / len(predictions),
            2,
        )