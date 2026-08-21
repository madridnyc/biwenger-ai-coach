from __future__ import annotations

from sqlalchemy.orm import Session, joinedload

from app.models.league_member import LeagueMember
from app.models.player import Player
from app.models.squad_player import SquadPlayer
from app.schemas.formation_optimization import (
    FormationCandidate,
    FormationOptimizationResponse,
)
from app.schemas.lineup_selection import (
    LineupSelectionPlayer,
)
from app.services.fixtures import (
    PlayerFixtureContextService,
)
from app.services.lineup.player_selector import (
    PlayerSelector,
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


class FormationOptimizer:
    FORMATIONS = {
        "4-4-2": {
            "defender": 4,
            "midfielder": 4,
            "forward": 2,
        },
        "4-3-3": {
            "defender": 4,
            "midfielder": 3,
            "forward": 3,
        },
        "3-5-2": {
            "defender": 3,
            "midfielder": 5,
            "forward": 2,
        },
        "5-3-2": {
            "defender": 5,
            "midfielder": 3,
            "forward": 2,
        },
        "3-4-3": {
            "defender": 3,
            "midfielder": 4,
            "forward": 3,
        },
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
        self.player_selector = (
            PlayerSelector()
        )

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

    def optimize(
        self,
        db: Session,
        *,
        league_member_id: int,
        exclude_injured: bool = True,
    ) -> FormationOptimizationResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        formation_candidates: list[
            FormationCandidate
        ] = []

        for (
            formation_name,
            requirements,
        ) in self.FORMATIONS.items():
            candidate = (
                self._evaluate_formation(
                    db=db,
                    league_member_id=(
                        league_member_id
                    ),
                    formation_name=(
                        formation_name
                    ),
                    requirements=requirements,
                    exclude_injured=(
                        exclude_injured
                    ),
                )
            )

            formation_candidates.append(
                candidate
            )

        viable_candidates = [
            candidate
            for candidate
            in formation_candidates
            if candidate.viable
        ]

        viable_candidates.sort(
            key=lambda candidate: (
                -candidate.total_score,
                -candidate.average_score,
                candidate.formation,
            )
        )

        selected_candidate = (
            viable_candidates[0]
            if viable_candidates
            else None
        )

        starting_lineup = (
            selected_candidate.selected_players
            if selected_candidate is not None
            else []
        )

        selected_squad_player_ids = {
            player.squad_player_id
            for player in starting_lineup
        }

        bench = self._build_bench(
            db=db,
            league_member_id=(
                league_member_id
            ),
            selected_squad_player_ids=(
                selected_squad_player_ids
            ),
            exclude_injured=(
                exclude_injured
            ),
        )

        return FormationOptimizationResponse(
            league_member_id=(
                league_member.id
            ),
            exclude_injured=(
                exclude_injured
            ),
            selected_formation=(
                selected_candidate.formation
                if selected_candidate is not None
                else None
            ),
            total_score=(
                selected_candidate.total_score
                if selected_candidate is not None
                else 0
            ),
            average_score=(
                selected_candidate.average_score
                if selected_candidate is not None
                else 0.0
            ),
            starting_lineup=(
                starting_lineup
            ),
            bench=bench,
            evaluated_formations=(
                formation_candidates
            ),
        )

    def _evaluate_formation(
        self,
        db: Session,
        *,
        league_member_id: int,
        formation_name: str,
        requirements: dict[str, int],
        exclude_injured: bool,
    ) -> FormationCandidate:
        goalkeeper_selection = (
            self.player_selector
            .select_players(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                position="goalkeeper",
                count=1,
                exclude_injured=(
                    exclude_injured
                ),
            )
        )

        defender_selection = (
            self.player_selector
            .select_players(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                position="defender",
                count=requirements[
                    "defender"
                ],
                exclude_injured=(
                    exclude_injured
                ),
            )
        )

        midfielder_selection = (
            self.player_selector
            .select_players(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                position="midfielder",
                count=requirements[
                    "midfielder"
                ],
                exclude_injured=(
                    exclude_injured
                ),
            )
        )

        forward_selection = (
            self.player_selector
            .select_players(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                position="forward",
                count=requirements[
                    "forward"
                ],
                exclude_injured=(
                    exclude_injured
                ),
            )
        )

        if (
            goalkeeper_selection is None
            or defender_selection is None
            or midfielder_selection is None
            or forward_selection is None
        ):
            return FormationCandidate(
                formation=formation_name,
                defenders=requirements[
                    "defender"
                ],
                midfielders=requirements[
                    "midfielder"
                ],
                forwards=requirements[
                    "forward"
                ],
                viable=False,
                total_score=0,
                average_score=0.0,
                selected_players=[],
            )

        viable = (
            goalkeeper_selection.selected_count
            == 1
            and defender_selection.selected_count
            == requirements["defender"]
            and midfielder_selection.selected_count
            == requirements["midfielder"]
            and forward_selection.selected_count
            == requirements["forward"]
        )

        if not viable:
            return FormationCandidate(
                formation=formation_name,
                defenders=requirements[
                    "defender"
                ],
                midfielders=requirements[
                    "midfielder"
                ],
                forwards=requirements[
                    "forward"
                ],
                viable=False,
                total_score=0,
                average_score=0.0,
                selected_players=[],
            )

        selected_players = [
            *goalkeeper_selection.selected_players,
            *defender_selection.selected_players,
            *midfielder_selection.selected_players,
            *forward_selection.selected_players,
        ]

        total_score = sum(
            player.score
            for player in selected_players
        )

        average_score = round(
            total_score
            / len(selected_players),
            2,
        )

        return FormationCandidate(
            formation=formation_name,
            defenders=requirements[
                "defender"
            ],
            midfielders=requirements[
                "midfielder"
            ],
            forwards=requirements[
                "forward"
            ],
            viable=True,
            total_score=total_score,
            average_score=average_score,
            selected_players=(
                selected_players
            ),
        )

    def _build_bench(
        self,
        db: Session,
        *,
        league_member_id: int,
        selected_squad_player_ids: set[int],
        exclude_injured: bool,
    ) -> list[LineupSelectionPlayer]:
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
                == league_member_id
            )
            .order_by(
                SquadPlayer.id.asc()
            )
            .all()
        )

        bench: list[
            LineupSelectionPlayer
        ] = []

        for squad_entry in squad_entries:
            if (
                squad_entry.id
                in selected_squad_player_ids
            ):
                continue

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

            bench.append(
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

        bench.sort(
            key=lambda item: (
                -item.score,
                -item.starting_probability,
                -item.expected_minutes,
                item.position,
                item.player_name.lower(),
            )
        )

        return bench

    @classmethod
    def _is_definitely_unavailable(
        cls,
        player: Player,
    ) -> bool:
        """
        Excluye únicamente las bajas confirmadas.

        Un jugador con estado de duda sigue disponible
        para el optimizador y conservará su aviso visual.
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