from typing import Any

from sqlalchemy.orm import Session

from app.models.league_member import LeagueMember
from app.schemas.lineup_optimization import (
    LineupOptimizationResponse,
)
from app.services.lineup.captain_selector import (
    CaptainSelector,
)
from app.services.lineup.formation_optimizer import (
    FormationOptimizer,
)
from app.services.prediction import (
    PlayerPredictionService,
)


class LineupOptimizer:
    def __init__(self) -> None:
        self.formation_optimizer = (
            FormationOptimizer()
        )

        self.captain_selector = (
            CaptainSelector()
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
        alternatives_limit: int = 3,
    ) -> LineupOptimizationResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        formation_result = (
            self.formation_optimizer.optimize(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                exclude_injured=(
                    exclude_injured
                ),
            )
        )

        if formation_result is None:
            return None

        captain_result = (
            self.captain_selector.select_captain(
                db=db,
                league_member_id=(
                    league_member_id
                ),
                exclude_injured=(
                    exclude_injured
                ),
                alternatives_limit=(
                    alternatives_limit
                ),
            )
        )

        captain = (
            captain_result.captain
            if captain_result is not None
            else None
        )

        expected_points = 0.0

        for selected_player in (
            formation_result.starting_lineup
        ):
            prediction = (
                self.prediction_service.predict_player(
                    db=db,
                    player_id=(
                        selected_player.player_id
                    ),
                )
            )

            if prediction is None:
                continue

            expected_points += float(
                prediction.next_fixture_points
            )

        warnings = self._build_warnings(
            formation=(
                formation_result.selected_formation
            ),
            starting_lineup=(
                formation_result.starting_lineup
            ),
            captain_available=(
                captain is not None
            ),
        )

        complete_lineup = (
            len(
                formation_result.starting_lineup
            )
            == 11
        )

        return LineupOptimizationResponse(
            league_member_id=(
                league_member.id
            ),
            formation=(
                formation_result.selected_formation
            ),
            exclude_injured=(
                exclude_injured
            ),
            starting_lineup=(
                formation_result.starting_lineup
            ),
            bench=(
                formation_result.bench
            ),
            captain=captain,
            total_score=(
                formation_result.total_score
            ),
            average_score=(
                formation_result.average_score
            ),
            expected_points=(
                expected_points
            ),
            complete_lineup=(
                complete_lineup
            ),
            warnings=(
                warnings
            ),
        )

    @staticmethod
    def _build_warnings(
        *,
        formation: str | None,
        starting_lineup: list[Any],
        captain_available: bool,
    ) -> list[str]:
        warnings: list[str] = []

        starting_lineup_count = len(
            starting_lineup
        )

        if formation is None:
            warnings.append(
                "No existe ninguna formación viable "
                "con los jugadores disponibles."
            )

        if starting_lineup_count < 11:
            warnings.append(
                f"Solo hay {starting_lineup_count} "
                "jugador(es) disponibles para el "
                "once titular."
            )

        if not captain_available:
            warnings.append(
                "No se ha podido seleccionar "
                "un capitán."
            )

        invalid_team_names = {
            "",
            "-",
            "none",
            "null",
            "unknown",
            "desconocido",
            "sin equipo",
            "sin club",
            "libre",
            "agente libre",
            "free agent",
            "no disponible",
            "equipo no disponible",
            "club no disponible",
        }

        for selected_player in (
            starting_lineup
        ):
            player_id = getattr(
                selected_player,
                "player_id",
                None,
            )

            player_name = getattr(
                selected_player,
                "player_name",
                None,
            )

            if not player_name:
                player_name = (
                    f"Jugador {player_id}"
                    if player_id is not None
                    else "Un jugador"
                )

            team_name = getattr(
                selected_player,
                "team_name",
                None,
            )

            normalized_team_name = (
                str(
                    team_name
                )
                .strip()
                .lower()
                if team_name is not None
                else ""
            )

            has_invalid_team = (
                normalized_team_name
                in invalid_team_names
            )

            if has_invalid_team:
                warnings.append(
                    f"{player_name} aparece sin "
                    "equipo asignado en el once "
                    "titular. Sus datos de rival, "
                    "calendario y probabilidad de "
                    "jugar pueden no ser fiables."
                )

        return list(
            dict.fromkeys(
                warnings
            )
        )