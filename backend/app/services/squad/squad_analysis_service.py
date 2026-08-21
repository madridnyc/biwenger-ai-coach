from sqlalchemy.orm import Session, joinedload

from app.models.league_member import LeagueMember
from app.models.squad_player import SquadPlayer
from app.schemas.squad_analysis import (
    SquadAnalysisResponse,
    SquadPlayerAnalysis,
)
from app.services.scoring.action_classifier import ActionClassifier
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)


class SquadAnalysisService:
    REQUIRED_POSITIONS = {
        "goalkeeper",
        "defender",
        "midfielder",
        "forward",
    }

    def __init__(self) -> None:
        self.score_service = PlayerScoreService()

    def get_squad_analysis(
        self,
        db: Session,
        league_member_id: int,
    ) -> SquadAnalysisResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        squad_entries = (
            db.query(SquadPlayer)
            .options(
                joinedload(SquadPlayer.player),
            )
            .filter(
                SquadPlayer.league_member_id
                == league_member_id
            )
            .order_by(SquadPlayer.id.asc())
            .all()
        )

        analyzed_players: list[SquadPlayerAnalysis] = []
        position_distribution: dict[str, int] = {}

        squad_value = 0
        injured_players_count = 0

        for squad_entry in squad_entries:
            player = squad_entry.player

            player_score = self.score_service.get_player_score(
                db=db,
                player_id=player.id,
            )

            if player_score is None:
                continue

            current_value = (
                squad_entry.current_value
                if squad_entry.current_value > 0
                else player.price
            )

            action = ActionClassifier.classify(
                player_score.score
            )

            analyzed_player = SquadPlayerAnalysis(
                squad_player_id=squad_entry.id,
                player_id=player.id,
                player_name=player.name,
                position=player.position,
                current_value=current_value,
                score=player_score.score,
                grade=player_score.grade,
                action=action,
                injured=player.injured,
                is_captain=squad_entry.is_captain,
                is_transferable=squad_entry.is_transferable,
            )

            analyzed_players.append(analyzed_player)

            squad_value += current_value

            if player.injured:
                injured_players_count += 1

            position_distribution[player.position] = (
                position_distribution.get(
                    player.position,
                    0,
                )
                + 1
            )

        players_count = len(analyzed_players)

        average_score = self._calculate_average_score(
            analyzed_players
        )

        overall_score = round(average_score)

        players_by_score = sorted(
            analyzed_players,
            key=lambda item: (
                -item.score,
                item.player_name.lower(),
            ),
        )

        best_players = players_by_score[:3]

        worst_players = sorted(
            analyzed_players,
            key=lambda item: (
                item.score,
                item.player_name.lower(),
            ),
        )[:3]

        recommended_sales = [
            player
            for player in sorted(
                analyzed_players,
                key=lambda item: (
                    item.score,
                    item.player_name.lower(),
                ),
            )
            if player.action == "sell"
        ]

        captain = next(
            (
                player
                for player in analyzed_players
                if player.is_captain
            ),
            None,
        )

        strengths = self._build_strengths(
            average_score=average_score,
            injured_players_count=injured_players_count,
            position_distribution=position_distribution,
            players_count=players_count,
        )

        weaknesses = self._build_weaknesses(
            average_score=average_score,
            injured_players_count=injured_players_count,
            position_distribution=position_distribution,
            players_count=players_count,
            recommended_sales_count=len(recommended_sales),
        )

        return SquadAnalysisResponse(
            league_member_id=league_member.id,
            team_name=league_member.team_name,
            balance=league_member.balance,
            squad_value=squad_value,
            total_wealth=(
                league_member.balance
                + squad_value
            ),
            players_count=players_count,
            injured_players_count=injured_players_count,
            average_score=average_score,
            overall_score=overall_score,
            position_distribution=position_distribution,
            captain=captain,
            best_players=best_players,
            worst_players=worst_players,
            recommended_sales=recommended_sales,
            strengths=strengths,
            weaknesses=weaknesses,
        )

    @staticmethod
    def _calculate_average_score(
        players: list[SquadPlayerAnalysis],
    ) -> float:
        if not players:
            return 0.0

        total_score = sum(
            player.score
            for player in players
        )

        return round(
            total_score / len(players),
            2,
        )

    def _build_strengths(
        self,
        *,
        average_score: float,
        injured_players_count: int,
        position_distribution: dict[str, int],
        players_count: int,
    ) -> list[str]:
        strengths: list[str] = []

        if players_count == 0:
            return strengths

        if average_score >= 70:
            strengths.append(
                "La plantilla tiene una puntuación media alta."
            )

        if injured_players_count == 0:
            strengths.append(
                "No hay jugadores lesionados en la plantilla."
            )

        if self.REQUIRED_POSITIONS.issubset(
            position_distribution.keys()
        ):
            strengths.append(
                "La plantilla dispone de jugadores "
                "en todas las posiciones principales."
            )

        return strengths

    def _build_weaknesses(
        self,
        *,
        average_score: float,
        injured_players_count: int,
        position_distribution: dict[str, int],
        players_count: int,
        recommended_sales_count: int,
    ) -> list[str]:
        weaknesses: list[str] = []

        if players_count == 0:
            weaknesses.append(
                "La plantilla no tiene jugadores."
            )

            return weaknesses

        if average_score < 50:
            weaknesses.append(
                "La puntuación media de la plantilla es baja."
            )

        if injured_players_count > 0:
            weaknesses.append(
                f"Hay {injured_players_count} jugador(es) lesionado(s)."
            )

        missing_positions = sorted(
            self.REQUIRED_POSITIONS
            - position_distribution.keys()
        )

        if missing_positions:
            weaknesses.append(
                "Faltan jugadores en estas posiciones: "
                + ", ".join(missing_positions)
                + "."
            )

        if recommended_sales_count > 0:
            weaknesses.append(
                f"Hay {recommended_sales_count} jugador(es) "
                "con recomendación de venta."
            )

        return weaknesses