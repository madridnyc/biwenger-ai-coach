from datetime import datetime, timezone
from time import perf_counter

from sqlalchemy.orm import Session

from app.models.league_member import LeagueMember
from app.schemas.coach_plan import CoachPlanResponse
from app.schemas.lineup_selection import (
    LineupSelectionPlayer,
)
from app.schemas.planning_result import (
    PlanningResultResponse,
)
from app.services.decision import TransferOptimizer
from app.services.decision_engine import (
    PlayerDecisionAggregator,
)
from app.services.lineup import LineupOptimizer
from app.services.planning.cache_service import (
    CoachPlanCache,
)
from app.services.planning.goalscorer_selector import (
    GoalscorerSelector,
)
from app.services.planning.plan_diff_service import (
    PlanDiffService,
)
from app.services.planning.squad_strategy_summary_service import (
    SquadStrategySummaryService,
)
from app.services.squad import SquadAnalysisService


class AnalysisPlanner:
    @staticmethod
    def _log_step(
        message: str,
        started_at: float,
    ) -> float:
        elapsed = perf_counter() - started_at
        print(
            f"[AnalysisPlanner] {message}: {elapsed:.2f} s",
            flush=True,
        )
        return perf_counter()

    def __init__(self) -> None:
        self.lineup_optimizer = LineupOptimizer()
        self.transfer_optimizer = TransferOptimizer()
        self.squad_analysis_service = (
            SquadAnalysisService()
        )
        self.goalscorer_selector = (
            GoalscorerSelector()
        )
        self.plan_diff_service = PlanDiffService()
        self.decision_aggregator = (
            PlayerDecisionAggregator()
        )
        self.strategy_summary_service = (
            SquadStrategySummaryService()
        )

    def run_for_member(
        self,
        db: Session,
        *,
        league_member_id: int,
        transfer_limit: int = 5,
        exclude_injured: bool = True,
    ) -> CoachPlanResponse | None:
        plan = self._build_plan(
            db=db,
            league_member_id=(
                league_member_id
            ),
            transfer_limit=transfer_limit,
            exclude_injured=(
                exclude_injured
            ),
        )

        if plan is None:
            return None

        CoachPlanCache.set(
            plan
        )

        return plan

    def run_for_member_with_diff(
        self,
        db: Session,
        *,
        league_member_id: int,
        transfer_limit: int = 5,
        exclude_injured: bool = True,
    ) -> PlanningResultResponse | None:
        old_plan = CoachPlanCache.get(
            league_member_id
        )

        new_plan = self._build_plan(
            db=db,
            league_member_id=(
                league_member_id
            ),
            transfer_limit=transfer_limit,
            exclude_injured=(
                exclude_injured
            ),
        )

        if new_plan is None:
            return None

        diff = self.plan_diff_service.compare(
            old_plan=old_plan,
            new_plan=new_plan,
        )

        CoachPlanCache.set(
            new_plan
        )

        return PlanningResultResponse(
            plan=new_plan,
            diff=diff,
        )

    def run_all(
        self,
        db: Session,
        *,
        transfer_limit: int = 5,
        exclude_injured: bool = True,
    ) -> list[CoachPlanResponse]:
        league_members = (
            db.query(LeagueMember)
            .order_by(
                LeagueMember.id.asc()
            )
            .all()
        )

        plans: list[
            CoachPlanResponse
        ] = []

        for league_member in league_members:
            plan = self.run_for_member(
                db=db,
                league_member_id=(
                    league_member.id
                ),
                transfer_limit=(
                    transfer_limit
                ),
                exclude_injured=(
                    exclude_injured
                ),
            )

            if plan is not None:
                plans.append(
                    plan
                )

        return plans

    def run_all_with_diff(
        self,
        db: Session,
        *,
        transfer_limit: int = 5,
        exclude_injured: bool = True,
    ) -> list[PlanningResultResponse]:
        league_members = (
            db.query(LeagueMember)
            .order_by(
                LeagueMember.id.asc()
            )
            .all()
        )

        results: list[
            PlanningResultResponse
        ] = []

        for league_member in league_members:
            result = (
                self.run_for_member_with_diff(
                    db=db,
                    league_member_id=(
                        league_member.id
                    ),
                    transfer_limit=(
                        transfer_limit
                    ),
                    exclude_injured=(
                        exclude_injured
                    ),
                )
            )

            if result is not None:
                results.append(
                    result
                )

        return results

    def _build_plan(
        self,
        db: Session,
        *,
        league_member_id: int,
        transfer_limit: int,
        exclude_injured: bool,
    ) -> CoachPlanResponse | None:
        started_at = perf_counter()

        print(
            (
                "[AnalysisPlanner] Inicio del plan "
                f"para league_member_id={league_member_id}"
            ),
            flush=True,
        )

        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        started_at = self._log_step(
            "LeagueMember cargado",
            started_at,
        )

        if league_member is None:
            return None

        print(
            "[AnalysisPlanner] Iniciando LineupOptimizer...",
            flush=True,
        )

        lineup_result = (
            self.lineup_optimizer.optimize(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                exclude_injured=(
                    exclude_injured
                ),
                alternatives_limit=3,
            )
        )

        started_at = self._log_step(
            "LineupOptimizer terminado",
            started_at,
        )

        if lineup_result is None:
            return None

        print(
            "[AnalysisPlanner] Iniciando TransferOptimizer...",
            flush=True,
        )

        transfer_result = (
            self.transfer_optimizer.optimize(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                limit=transfer_limit,
                same_position_only=True,
            )
        )

        started_at = self._log_step(
            "TransferOptimizer terminado",
            started_at,
        )

        if transfer_result is None:
            return None

        print(
            "[AnalysisPlanner] Iniciando SquadAnalysisService...",
            flush=True,
        )

        squad_analysis = (
            self.squad_analysis_service
            .get_squad_analysis(
                db=db,
                league_member_id=(
                    league_member_id
                ),
            )
        )

        started_at = self._log_step(
            "SquadAnalysisService terminado",
            started_at,
        )

        if squad_analysis is None:
            return None

        print(
            "[AnalysisPlanner] Iniciando GoalscorerSelector...",
            flush=True,
        )

        goalscorer = (
            self.goalscorer_selector
            .select_goalscorer(
                db=db,
                starting_lineup=(
                    lineup_result
                    .starting_lineup
                ),
            )
        )

        started_at = self._log_step(
            "GoalscorerSelector terminado",
            started_at,
        )

        print(
            "[AnalysisPlanner] Iniciando PlayerDecisionAggregator...",
            flush=True,
        )

        decision_aggregation = (
            self.decision_aggregator
            .aggregate_for_member(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                maximum_decisions=10,
            )
        )

        started_at = self._log_step(
            "PlayerDecisionAggregator terminado",
            started_at,
        )

        recommended_sales = [
            LineupSelectionPlayer(
                squad_player_id=(
                    player.squad_player_id
                ),
                player_id=(
                    player.player_id
                ),
                player_name=(
                    player.player_name
                ),
                position=player.position,
                score=player.score,
                grade=player.grade,
                fixture_adjustment=(
                    getattr(
                        player,
                        "fixture_adjustment",
                        0,
                    )
                ),
                fixture_context_score=(
                    getattr(
                        player,
                        "fixture_context_score",
                        None,
                    )
                ),
                fixture_context_level=(
                    getattr(
                        player,
                        "fixture_context_level",
                        None,
                    )
                ),
                opponent_name=(
                    getattr(
                        player,
                        "opponent_name",
                        None,
                    )
                ),
                is_home=(
                    getattr(
                        player,
                        "is_home",
                        None,
                    )
                ),
                fixture_reason=(
                    getattr(
                        player,
                        "fixture_reason",
                        None,
                    )
                ),
                fixture_confidence=(
                    getattr(
                        player,
                        "fixture_confidence",
                        None,
                    )
                ),
                current_value=(
                    player.current_value
                ),
                injured=player.injured,
                is_captain=(
                    player.is_captain
                ),
            )
            for player in (
                squad_analysis
                .recommended_sales
            )
        ]

        strategic_decisions = (
            decision_aggregation.top_decisions
            if decision_aggregation
            is not None
            else []
        )

        all_strategic_decisions = (
            decision_aggregation.all_decisions
            if decision_aggregation
            is not None
            else []
        )

        strategic_confidence = (
            decision_aggregation
            .average_confidence
            if decision_aggregation
            is not None
            else 0.0
        )

        print(
            "[AnalysisPlanner] Iniciando StrategySummaryService...",
            flush=True,
        )

        strategy_summary = (
            self.strategy_summary_service
            .build(
                decisions=(
                    all_strategic_decisions
                ),
            )
        )

        started_at = self._log_step(
            "StrategySummaryService terminado",
            started_at,
        )

        plan_confidence = (
            self._calculate_confidence(
                complete_lineup=(
                    lineup_result
                    .complete_lineup
                ),
                captain_confidence=(
                    lineup_result
                    .captain
                    .prediction_confidence
                    if lineup_result.captain
                    is not None
                    else 0.0
                ),
                goalscorer_confidence=(
                    goalscorer
                    .prediction_confidence
                    if goalscorer is not None
                    else 0.0
                ),
                transfer_recommendations_count=len(
                    transfer_result
                    .recommendations
                ),
                strategic_confidence=(
                    strategic_confidence
                ),
            )
        )

        result = CoachPlanResponse(
            league_member_id=(
                league_member.id
            ),
            generated_at=datetime.now(
                timezone.utc
            ),
            formation=(
                lineup_result.formation
            ),
            complete_lineup=(
                lineup_result
                .complete_lineup
            ),
            starting_lineup=(
                lineup_result
                .starting_lineup
            ),
            bench=(
                lineup_result.bench
            ),
            captain=(
                lineup_result.captain
            ),
            goalscorer=goalscorer,
            expected_points=(
                lineup_result
                .expected_points
            ),
            lineup_score=(
                lineup_result.total_score
            ),
            lineup_average_score=(
                lineup_result
                .average_score
            ),
            recommended_transfers=(
                transfer_result
                .recommendations
            ),
            recommended_sales=(
                recommended_sales
            ),
            strategic_decisions=(
                strategic_decisions
            ),
            strategic_decisions_count=len(
                strategic_decisions
            ),
            strategic_confidence=(
                strategic_confidence
            ),
            strategy_summary=(
                strategy_summary
            ),
            confidence=(
                plan_confidence
            ),
            warnings=(
                lineup_result.warnings
            ),
        )

        self._log_step(
            "CoachPlanResponse construido",
            started_at,
        )

        return result

    @staticmethod
    def _calculate_confidence(
        *,
        complete_lineup: bool,
        captain_confidence: float,
        goalscorer_confidence: float,
        transfer_recommendations_count: int,
        strategic_confidence: float = 0.0,
    ) -> float:
        lineup_factor = (
            1.0
            if complete_lineup
            else 0.0
        )

        transfer_factor = min(
            transfer_recommendations_count
            / 3,
            1.0,
        )

        normalized_strategic_confidence = max(
            0.0,
            min(
                strategic_confidence,
                1.0,
            ),
        )

        confidence = (
            lineup_factor * 0.30
            + captain_confidence * 0.20
            + goalscorer_confidence * 0.15
            + transfer_factor * 0.15
            + normalized_strategic_confidence
            * 0.20
        )

        return round(
            max(
                0.0,
                min(
                    1.0,
                    confidence,
                ),
            ),
            2,
        )