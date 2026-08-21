from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.decision_memory import DecisionMemory
from app.models.league_member import LeagueMember
from app.schemas.coach_plan import CoachPlanResponse
from app.schemas.coach_plan_diff import (
    CoachPlanDiffResponse,
    PlanChange,
)
from app.schemas.decision_memory import (
    DecisionOutcome,
    DecisionUserResponse,
)


class DecisionMemoryService:
    SEVERITY_ORDER = {
        "low": 1,
        "medium": 2,
        "high": 3,
        "critical": 4,
    }

    def record_diff(
        self,
        db: Session,
        *,
        plan: CoachPlanResponse,
        diff: CoachPlanDiffResponse,
        minimum_severity: str = "medium",
    ) -> list[DecisionMemory]:
        """
        Guarda en memoria estratégica los cambios relevantes
        detectados entre el plan anterior y el nuevo.
        """

        league_member = db.get(
            LeagueMember,
            plan.league_member_id,
        )

        if league_member is None:
            return []

        memories: list[DecisionMemory] = []

        for change in diff.changes:
            if not self._meets_minimum_severity(
                severity=change.severity,
                minimum_severity=minimum_severity,
            ):
                continue

            memory = self._build_memory(
                plan=plan,
                change=change,
            )

            db.add(memory)
            memories.append(memory)

        if not memories:
            return []

        db.commit()

        for memory in memories:
            db.refresh(memory)

        return memories

    def get_for_member(
        self,
        db: Session,
        *,
        league_member_id: int,
        limit: int = 50,
    ) -> list[DecisionMemory]:
        return (
            db.query(DecisionMemory)
            .filter(
                DecisionMemory.league_member_id
                == league_member_id
            )
            .order_by(
                DecisionMemory.recommended_at.desc(),
                DecisionMemory.id.desc(),
            )
            .limit(limit)
            .all()
        )

    def get_pending_for_member(
        self,
        db: Session,
        *,
        league_member_id: int,
    ) -> list[DecisionMemory]:
        return (
            db.query(DecisionMemory)
            .filter(
                DecisionMemory.league_member_id
                == league_member_id,
                DecisionMemory.user_response == "pending",
            )
            .order_by(
                DecisionMemory.recommended_at.desc(),
                DecisionMemory.id.desc(),
            )
            .all()
        )

    def update_user_response(
        self,
        db: Session,
        *,
        memory_id: int,
        user_response: DecisionUserResponse,
    ) -> DecisionMemory | None:
        memory = db.get(
            DecisionMemory,
            memory_id,
        )

        if memory is None:
            return None

        memory.user_response = user_response

        memory.responded_at = (
            None
            if user_response == "pending"
            else datetime.now(timezone.utc)
        )

        db.commit()
        db.refresh(memory)

        return memory

    def evaluate_outcome(
        self,
        db: Session,
        *,
        memory_id: int,
        outcome: DecisionOutcome,
        actual_impact: float | None = None,
    ) -> DecisionMemory | None:
        memory = db.get(
            DecisionMemory,
            memory_id,
        )

        if memory is None:
            return None

        memory.outcome = outcome
        memory.actual_impact = actual_impact

        memory.evaluated_at = (
            None
            if outcome == "pending"
            else datetime.now(timezone.utc)
        )

        db.commit()
        db.refresh(memory)

        return memory

    def _build_memory(
        self,
        *,
        plan: CoachPlanResponse,
        change: PlanChange,
    ) -> DecisionMemory:
        context = {
            "severity": change.severity,
            "old_value": change.old_value,
            "new_value": change.new_value,
            "plan_generated_at": (
                plan.generated_at.isoformat()
            ),
            "formation": plan.formation,
            "expected_points": plan.expected_points,
            "plan_confidence": plan.confidence,
        }

        return DecisionMemory(
            league_member_id=plan.league_member_id,
            recommendation_id=None,
            player_id=self._extract_player_id(
                plan=plan,
                change=change,
            ),
            decision_type=change.change_type,
            action=self._get_action(change),
            source="automatic_coach",
            user_response="pending",
            outcome="pending",
            confidence=plan.confidence,
            expected_impact=self._get_expected_impact(
                change
            ),
            actual_impact=None,
            title=change.title,
            reason=change.message,
            context_data=json.dumps(
                context,
                ensure_ascii=False,
                default=str,
            ),
            recommended_at=plan.generated_at,
        )

    @staticmethod
    def _get_action(
        change: PlanChange,
    ) -> str:
        actions = {
            "plan_created": "review_plan",
            "formation_changed": "change_formation",
            "lineup_changed": "change_lineup",
            "captain_changed": "change_captain",
            "goalscorer_changed": "change_goalscorer",
            "transfers_changed": "execute_transfer",
            "sales_changed": "sell_player",
            "expected_points_changed": "review_lineup",
            "confidence_changed": "review_confidence",
            "warnings_added": "resolve_warning",
            "warnings_resolved": "continue_plan",
        }

        return actions.get(
            change.change_type,
            "review_change",
        )

    @staticmethod
    def _get_expected_impact(
        change: PlanChange,
    ) -> float | None:
        if (
            change.change_type
            == "expected_points_changed"
            and isinstance(change.old_value, (int, float))
            and isinstance(change.new_value, (int, float))
        ):
            return float(
                change.new_value
                - change.old_value
            )

        return None

    @staticmethod
    def _extract_player_id(
        *,
        plan: CoachPlanResponse,
        change: PlanChange,
    ) -> int | None:
        if change.change_type == "captain_changed":
            return (
                plan.captain.player_id
                if plan.captain is not None
                else None
            )

        if change.change_type == "goalscorer_changed":
            return (
                plan.goalscorer.player_id
                if plan.goalscorer is not None
                else None
            )

        return None

    def _meets_minimum_severity(
        self,
        *,
        severity: str,
        minimum_severity: str,
    ) -> bool:
        severity_value = self.SEVERITY_ORDER.get(
            severity,
            0,
        )

        minimum_value = self.SEVERITY_ORDER.get(
            minimum_severity,
            self.SEVERITY_ORDER["medium"],
        )

        return severity_value >= minimum_value