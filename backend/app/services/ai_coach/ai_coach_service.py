from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.league_member import LeagueMember
from app.models.player import Player
from app.schemas.ai_coach import (
    AICoachChatResponse,
    AICoachRelatedPlayer,
    AICoachSuggestedQuestion,
)
from app.services.ai_coach.intent_detector import (
    AICoachIntentDetector,
)
from app.services.ai_coach.response_builder import (
    AICoachResponseBuilder,
)
from app.services.decision import TransferOptimizer
from app.services.planning.coach_orchestrator import (
    CoachOrchestrator,
)


class AICoachService:
    def __init__(self) -> None:
        self.intent_detector = (
            AICoachIntentDetector()
        )

        self.response_builder = (
            AICoachResponseBuilder()
        )

        self.orchestrator = (
            CoachOrchestrator()
        )

        self.transfer_optimizer = (
            TransferOptimizer()
        )

    def chat(
        self,
        db: Session,
        *,
        league_member_id: int,
        message: str,
    ) -> AICoachChatResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        detected = self.intent_detector.detect(
            message
        )

        orchestration = None
        optimization = None

        if detected.intent in {
            "daily_plan",
            "lineup",
            "captain",
            "goalscorer",
            "risks",
            "unknown",
        }:
            orchestration = (
                self.orchestrator
                .build_daily_coach_response(
                    db=db,
                    league_member_id=(
                        league_member_id
                    ),
                    transfer_limit=5,
                    exclude_injured=True,
                    minimum_severity="medium",
                    maximum_actions=10,
                )
            )

        if detected.intent in {
            "transfers",
            "sell",
        }:
            optimization = (
                self.transfer_optimizer.optimize(
                    db=db,
                    league_member_id=(
                        league_member_id
                    ),
                    limit=10,
                    same_position_only=True,
                )
            )

        if detected.intent == "daily_plan":
            if orchestration is None:
                return None

            (
                response_message,
                related_player_ids,
                warnings,
            ) = self.response_builder.build_daily_plan(
                orchestration
            )

        elif detected.intent == "lineup":
            if orchestration is None:
                return None

            (
                response_message,
                related_player_ids,
                warnings,
            ) = self.response_builder.build_lineup(
                orchestration
            )

        elif detected.intent == "captain":
            if orchestration is None:
                return None

            (
                response_message,
                related_player_ids,
                warnings,
            ) = self.response_builder.build_captain(
                orchestration
            )

        elif detected.intent == "goalscorer":
            if orchestration is None:
                return None

            (
                response_message,
                related_player_ids,
                warnings,
            ) = (
                self.response_builder
                .build_goalscorer(
                    orchestration
                )
            )

        elif detected.intent == "transfers":
            if optimization is None:
                return None

            (
                response_message,
                related_player_ids,
                warnings,
            ) = (
                self.response_builder
                .build_transfers(
                    optimization
                )
            )

        elif detected.intent == "sell":
            if optimization is None:
                return None

            (
                response_message,
                related_player_ids,
                warnings,
            ) = self.response_builder.build_sell(
                optimization
            )

        elif detected.intent == "balance":
            (
                response_message,
                related_player_ids,
                warnings,
            ) = self.response_builder.build_balance(
                league_member
            )

        elif detected.intent == "risks":
            if orchestration is None:
                return None

            (
                response_message,
                related_player_ids,
                warnings,
            ) = self.response_builder.build_risks(
                orchestration
            )

        elif detected.intent == "help":
            (
                response_message,
                related_player_ids,
                warnings,
            ) = self.response_builder.build_help()

        else:
            if orchestration is None:
                return None

            response_message = (
                "No he entendido completamente "
                "la pregunta. Este es el resumen "
                "más relevante del plan actual:\n\n"
                f"{orchestration.summary}\n\n"
                "Puedes preguntarme por el once, "
                "el capitán, el goleador, los fichajes, "
                "las ventas, el saldo o los riesgos."
            )

            related_player_ids = []
            warnings = []

        unique_player_ids = list(
            dict.fromkeys(
                related_player_ids
            )
        )

        related_players = (
            self._get_related_players(
                db=db,
                player_ids=unique_player_ids,
            )
        )

        return AICoachChatResponse(
            league_member_id=league_member_id,
            generated_at=datetime.now(
                timezone.utc
            ),
            message=response_message,
            intent=detected.intent,
            confidence=detected.confidence,
            related_player_ids=unique_player_ids,
            related_players=related_players,
            suggestions=self._build_suggestions(
                detected.intent
            ),
            warnings=warnings,
        )

    @staticmethod
    def _get_related_players(
        db: Session,
        *,
        player_ids: list[int],
    ) -> list[AICoachRelatedPlayer]:
        if not player_ids:
            return []

        players = (
            db.query(Player)
            .filter(
                Player.id.in_(
                    player_ids
                )
            )
            .all()
        )

        players_by_id = {
            player.id: player
            for player in players
        }

        related_players: list[
            AICoachRelatedPlayer
        ] = []

        for player_id in player_ids:
            player = players_by_id.get(
                player_id
            )

            if player is None:
                continue

            related_players.append(
                AICoachRelatedPlayer(
                    player_id=player.id,
                    player_name=player.name,
                )
            )

        return related_players

    @staticmethod
    def _build_suggestions(
        current_intent: str,
    ) -> list[
        AICoachSuggestedQuestion
    ]:
        suggestions = [
            AICoachSuggestedQuestion(
                label="Plan de hoy",
                message=(
                    "¿Qué debería hacer hoy?"
                ),
            ),
            AICoachSuggestedQuestion(
                label="Mejor fichaje",
                message=(
                    "¿Cuál es el mejor fichaje?"
                ),
            ),
            AICoachSuggestedQuestion(
                label="Once recomendado",
                message=(
                    "¿Cuál es mi once recomendado?"
                ),
            ),
            AICoachSuggestedQuestion(
                label="Riesgos",
                message=(
                    "¿Qué riesgos tiene mi plantilla?"
                ),
            ),
        ]

        return [
            suggestion
            for suggestion in suggestions
            if not (
                current_intent == "daily_plan"
                and suggestion.label
                == "Plan de hoy"
            )
            and not (
                current_intent == "transfers"
                and suggestion.label
                == "Mejor fichaje"
            )
            and not (
                current_intent == "lineup"
                and suggestion.label
                == "Once recomendado"
            )
            and not (
                current_intent == "risks"
                and suggestion.label
                == "Riesgos"
            )
        ][:3]