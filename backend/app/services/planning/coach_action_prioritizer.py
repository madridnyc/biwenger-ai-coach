from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.decision_memory import DecisionMemory
from app.schemas.coach_action import (
    CoachAction,
    CoachActionPrioritizationResponse,
    CoachActionUrgency,
)
from app.schemas.coach_notification import (
    CoachNotificationItem,
    CoachNotificationResponse,
)
from app.schemas.coach_plan import CoachPlanResponse


class CoachActionPrioritizer:
    SEVERITY_SCORE = {
        "low": 20.0,
        "medium": 45.0,
        "high": 75.0,
        "critical": 100.0,
    }

    URGENCY_BY_CHANGE_TYPE: dict[str, CoachActionUrgency] = {
        "warnings_added": "critical",
        "captain_changed": "high",
        "lineup_changed": "high",
        "formation_changed": "high",
        "transfers_changed": "high",
        "goalscorer_changed": "medium",
        "sales_changed": "medium",
        "expected_points_changed": "medium",
        "plan_created": "medium",
        "warnings_resolved": "low",
        "confidence_changed": "low",
    }

    def prioritize(
        self,
        db: Session,
        *,
        plan: CoachPlanResponse,
        notification: CoachNotificationResponse,
        maximum_actions: int = 5,
    ) -> CoachActionPrioritizationResponse:
        actions: list[CoachAction] = []

        for notification_item in notification.notifications:
            action = self._build_action(
                db=db,
                plan=plan,
                notification=notification_item,
            )

            actions.append(action)

        actions.sort(
            key=lambda action: (
                -action.priority_score,
                -action.confidence,
                action.action_type,
                action.title.lower(),
            )
        )

        selected_actions = actions[:maximum_actions]

        ranked_actions = [
            action.model_copy(
                update={
                    "rank": index,
                }
            )
            for index, action in enumerate(
                selected_actions,
                start=1,
            )
        ]

        return CoachActionPrioritizationResponse(
            league_member_id=plan.league_member_id,
            actions_count=len(ranked_actions),
            maximum_actions=maximum_actions,
            highest_priority_score=(
                ranked_actions[0].priority_score
                if ranked_actions
                else None
            ),
            top_actions=ranked_actions,
        )

    def _build_action(
        self,
        db: Session,
        *,
        plan: CoachPlanResponse,
        notification: CoachNotificationItem,
    ) -> CoachAction:
        confidence = self._get_action_confidence(
            plan=plan,
            notification=notification,
        )

        expected_impact = self._get_expected_impact(
            notification
        )

        urgency = self.URGENCY_BY_CHANGE_TYPE.get(
            notification.change_type,
            notification.severity,
        )

        memory_factor = self._calculate_memory_factor(
            db=db,
            league_member_id=plan.league_member_id,
            decision_type=notification.change_type,
        )

        priority_score = self._calculate_priority_score(
            severity=notification.severity,
            confidence=confidence,
            expected_impact=expected_impact,
            memory_factor=memory_factor,
        )

        player_id, player_name = self._extract_primary_player(
            plan=plan,
            notification=notification,
        )

        related_players = self._extract_related_players(
            notification
        )

        return CoachAction(
            rank=0,
            action_type=notification.change_type,
            source="automatic_coach",
            title=notification.title,
            instruction=notification.instruction,
            explanation=notification.message,
            priority_score=priority_score,
            confidence=confidence,
            expected_impact=expected_impact,
            urgency=urgency,
            player_id=player_id,
            player_name=player_name,
            related_players=related_players,
        )

    def _calculate_priority_score(
        self,
        *,
        severity: str,
        confidence: float,
        expected_impact: float | None,
        memory_factor: float,
    ) -> float:
        severity_score = self.SEVERITY_SCORE.get(
            severity,
            0.0,
        )

        confidence_score = (
            max(0.0, min(1.0, confidence))
            * 100
        )

        impact_score = self._normalize_impact(
            expected_impact
        )

        score = (
            severity_score * 0.40
            + confidence_score * 0.30
            + impact_score * 0.20
            + memory_factor * 0.10
        )

        return round(
            max(0.0, min(100.0, score)),
            2,
        )

    @staticmethod
    def _normalize_impact(
        expected_impact: float | None,
    ) -> float:
        if expected_impact is None:
            return 50.0

        normalized = (
            abs(expected_impact)
            / 20
            * 100
        )

        return max(
            0.0,
            min(100.0, normalized),
        )

    @staticmethod
    def _get_action_confidence(
        *,
        plan: CoachPlanResponse,
        notification: CoachNotificationItem,
    ) -> float:
        if (
            notification.change_type == "captain_changed"
            and plan.captain is not None
        ):
            return plan.captain.prediction_confidence

        if (
            notification.change_type == "goalscorer_changed"
            and plan.goalscorer is not None
        ):
            return plan.goalscorer.prediction_confidence

        if notification.change_type == "transfers_changed":
            if not plan.recommended_transfers:
                return plan.confidence

            transfer_confidences = [
                self_confidence
                for transfer in plan.recommended_transfers
                for self_confidence in [
                    CoachActionPrioritizer._get_transfer_confidence(
                        transfer
                    )
                ]
            ]

            return round(
                sum(transfer_confidences)
                / len(transfer_confidences),
                2,
            )

        return plan.confidence

    @staticmethod
    def _get_transfer_confidence(
        transfer,
    ) -> float:
        score_change = max(
            0.0,
            transfer.score_change,
        )

        confidence = min(
            0.50 + score_change / 20,
            1.0,
        )

        return round(confidence, 2)

    @staticmethod
    def _get_expected_impact(
        notification: CoachNotificationItem,
    ) -> float | None:
        if (
            notification.change_type
            == "expected_points_changed"
            and isinstance(
                notification.old_value,
                (int, float),
            )
            and isinstance(
                notification.new_value,
                (int, float),
            )
        ):
            return float(
                notification.new_value
                - notification.old_value
            )

        if notification.change_type == "lineup_changed":
            players_in = (
                notification.new_value
                if isinstance(
                    notification.new_value,
                    list,
                )
                else []
            )

            players_out = (
                notification.old_value
                if isinstance(
                    notification.old_value,
                    list,
                )
                else []
            )

            return float(
                len(players_in)
                + len(players_out)
            )

        if notification.change_type == "captain_changed":
            return 8.0

        if notification.change_type == "goalscorer_changed":
            return 5.0

        if notification.change_type == "transfers_changed":
            operations = (
                notification.new_value
                if isinstance(
                    notification.new_value,
                    list,
                )
                else []
            )

            return float(len(operations) * 5)

        if notification.change_type == "sales_changed":
            sales = (
                notification.new_value
                if isinstance(
                    notification.new_value,
                    list,
                )
                else []
            )

            return float(len(sales) * 2)

        return None

    def _calculate_memory_factor(
        self,
        db: Session,
        *,
        league_member_id: int,
        decision_type: str,
    ) -> float:
        evaluated_count = (
            db.query(func.count(DecisionMemory.id))
            .filter(
                DecisionMemory.league_member_id
                == league_member_id,
                DecisionMemory.decision_type
                == decision_type,
                DecisionMemory.outcome
                != "pending",
            )
            .scalar()
            or 0
        )

        if evaluated_count == 0:
            return 50.0

        positive_count = (
            db.query(func.count(DecisionMemory.id))
            .filter(
                DecisionMemory.league_member_id
                == league_member_id,
                DecisionMemory.decision_type
                == decision_type,
                DecisionMemory.outcome
                == "positive",
            )
            .scalar()
            or 0
        )

        success_rate = (
            positive_count
            / evaluated_count
        )

        return round(
            success_rate * 100,
            2,
        )

    @staticmethod
    def _extract_primary_player(
        *,
        plan: CoachPlanResponse,
        notification: CoachNotificationItem,
    ) -> tuple[int | None, str | None]:
        if (
            notification.change_type == "captain_changed"
            and plan.captain is not None
        ):
            return (
                plan.captain.player_id,
                plan.captain.player_name,
            )

        if (
            notification.change_type == "goalscorer_changed"
            and plan.goalscorer is not None
        ):
            return (
                plan.goalscorer.player_id,
                plan.goalscorer.player_name,
            )

        return None, None

    @staticmethod
    def _extract_related_players(
        notification: CoachNotificationItem,
    ) -> list[str]:
        players: list[str] = []

        if isinstance(notification.old_value, list):
            players.extend(
                str(value)
                for value in notification.old_value
            )

        if isinstance(notification.new_value, list):
            players.extend(
                str(value)
                for value in notification.new_value
            )

        return list(
            dict.fromkeys(players)
        )