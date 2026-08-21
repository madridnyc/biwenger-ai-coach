from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from app.models.league_member import LeagueMember
from app.models.player import Player
from app.models.squad_player import SquadPlayer
from app.schemas.lineup_selection import (
    LineupSelectionPlayer,
    LineupSelectionResponse,
    PlayerStatusBadge,
)
from app.services.fixtures import (
    PlayerFixtureContextService,
)
from app.services.lineup.player_visual_status import (
    PlayerVisualStatusService,
)
from app.services.prediction.player_prediction_service import (
    PlayerPredictionService,
)
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)


class PlayerSelector:
    ALLOWED_POSITIONS = {
        "goalkeeper",
        "defender",
        "midfielder",
        "forward",
    }

    DOUBTFUL_STATUSES = {
        "doubt",
        "doubtful",
        "questionable",
        "duda",
    }

    UNAVAILABLE_STATUSES = {
        "injured",
        "lesionado",
        "out",
        "unavailable",
        "not_available",
        "suspended",
        "suspension",
        "sanctioned",
        "sancionado",
        "not_called",
        "no_convocado",
    }

    def __init__(self) -> None:
        self.score_service = (
            PlayerScoreService()
        )

        self.fixture_context_service = (
            PlayerFixtureContextService()
        )

        self.visual_status_service = (
            PlayerVisualStatusService()
        )

        self.prediction_service = (
            PlayerPredictionService()
        )

    def select_players(
        self,
        db: Session,
        *,
        league_member_id: int,
        position: str,
        count: int,
        exclude_injured: bool = True,
    ) -> LineupSelectionResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        normalized_position = (
            position.strip().lower()
        )

        if (
            normalized_position
            not in self.ALLOWED_POSITIONS
        ):
            raise ValueError(
                "La posición indicada no es válida."
            )

        squad_entries = (
            db.query(SquadPlayer)
            .options(
                joinedload(
                    SquadPlayer.player
                ).joinedload(
                    Player.team_relation
                ),
            )
            .filter(
                SquadPlayer.league_member_id
                == league_member_id,
                SquadPlayer.player.has(
                    position=normalized_position,
                ),
            )
            .order_by(
                SquadPlayer.id.asc()
            )
            .all()
        )

        candidates: list[
            LineupSelectionPlayer
        ] = []

        for squad_entry in squad_entries:
            player = squad_entry.player

            if (
                exclude_injured
                and self._is_definitely_unavailable(
                    player
                )
            ):
                continue

            player_score = (
                self.score_service
                .get_player_score(
                    db=db,
                    player_id=player.id,
                )
            )

            if player_score is None:
                continue

            fixture_context = (
                self.fixture_context_service
                .get_player_context(
                    db=db,
                    player_id=player.id,
                )
            )

            prediction = (
                self.prediction_service
                .predict_player(
                    db=db,
                    player_id=player.id,
                )
            )

            starting_probability = (
                prediction.starting_probability
                if prediction is not None
                else 0.0
            )

            expected_minutes = (
                prediction.expected_minutes
                if prediction is not None
                else 0
            )

            fixture_adjustment = (
                self._extract_fixture_adjustment(
                    player_score
                )
            )

            fixture_reason = (
                self._extract_fixture_reason(
                    player_score
                )
            )

            current_value = (
                squad_entry.current_value
                if squad_entry.current_value > 0
                else player.price
            )

            team = player.team_relation

            candidates.append(
                LineupSelectionPlayer(
                    squad_player_id=(
                        squad_entry.id
                    ),
                    player_id=player.id,
                    player_name=player.name,
                    photo_url=(
                        player.photo_url
                    ),
                    position=player.position,
                    team_name=(
                        team.name
                        if team is not None
                        else player.team
                    ),
                    team_logo_url=(
                        team.logo_url
                        if team is not None
                        else None
                    ),
                    score=player_score.score,
                    grade=player_score.grade,
                    fixture_adjustment=(
                        fixture_adjustment
                    ),
                    fixture_context_score=(
                        fixture_context.context_score
                        if fixture_context is not None
                        else None
                    ),
                    fixture_context_level=(
                        fixture_context.context_level
                        if fixture_context is not None
                        else None
                    ),
                    opponent_name=(
                        fixture_context.opponent_name
                        if fixture_context is not None
                        else None
                    ),
                    is_home=(
                        fixture_context.is_home
                        if fixture_context is not None
                        else None
                    ),
                    fixture_reason=(
                        fixture_reason
                    ),
                    fixture_confidence=(
                        fixture_context.confidence
                        if fixture_context is not None
                        else None
                    ),
                    current_value=current_value,
                    price_increment=(
                        player.price_increment
                    ),
                    injured=player.injured,
                    status=player.status,
                    status_info=(
                        player.status_info
                    ),
                    starting_probability=(
                        starting_probability
                    ),
                    expected_minutes=(
                        expected_minutes
                    ),
                    availability_status=(
                        self.visual_status_service
                        .get_availability_status(
                            player=player,
                            recommended_starter=False,
                        )
                    ),
                    is_captain=(
                        squad_entry.is_captain
                    ),
                    status_badges=(
                        self.visual_status_service
                        .build_badges(
                            player=player,
                            squad_entry=squad_entry,
                            recommended_starter=False,
                        )
                    ),
                )
            )

        candidates.sort(
            key=lambda item: (
                -item.score,
                -item.starting_probability,
                -item.expected_minutes,
                -item.current_value,
                item.player_name.lower(),
            )
        )

        selected_players = (
            candidates[:count]
        )

        for selected_player in selected_players:
            normalized_status = (
                selected_player.status
                .strip()
                .lower()
                if selected_player.status
                else "ok"
            )

            if (
                normalized_status
                in self.DOUBTFUL_STATUSES
            ):
                selected_player.availability_status = (
                    "doubtful"
                )
            else:
                selected_player.availability_status = (
                    "recommended_starter"
                )

            selected_player.status_badges = [
                badge
                for badge
                in selected_player.status_badges
                if badge.code
                != "recommended_starter"
            ]

            selected_player.status_badges.insert(
                0,
                PlayerStatusBadge(
                    code=(
                        "recommended_starter"
                    ),
                    label=(
                        "Titular recomendado"
                    ),
                    level="positive",
                    tooltip=(
                        "Ha sido seleccionado para "
                        "el once recomendado por "
                        "el AI Coach."
                    ),
                ),
            )

        return LineupSelectionResponse(
            league_member_id=(
                league_member.id
            ),
            position=normalized_position,
            requested_count=count,
            selected_count=len(
                selected_players
            ),
            exclude_injured=(
                exclude_injured
            ),
            selected_players=(
                selected_players
            ),
        )

    @classmethod
    def _is_definitely_unavailable(
        cls,
        player: Player,
    ) -> bool:
        """
        Excluye únicamente las bajas confirmadas.

        Los jugadores en duda pueden participar en el
        cálculo de la alineación y mantienen su aviso.
        """
        normalized_status = (
            player.status.strip().lower()
            if player.status
            else "ok"
        )

        if (
            normalized_status
            in cls.DOUBTFUL_STATUSES
        ):
            return False

        return (
            player.injured
            or normalized_status
            in cls.UNAVAILABLE_STATUSES
        )

    @staticmethod
    def _extract_fixture_adjustment(
        player_score,
    ) -> int:
        for component in (
            player_score.components
        ):
            if (
                component.name
                == "fixture_context"
            ):
                return component.score

        return 0

    @staticmethod
    def _extract_fixture_reason(
        player_score,
    ) -> str | None:
        for component in (
            player_score.components
        ):
            if (
                component.name
                == "fixture_context"
            ):
                return component.reason

        return None