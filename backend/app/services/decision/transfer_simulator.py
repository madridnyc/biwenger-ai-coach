from sqlalchemy.orm import Session, joinedload

from app.models.league_member import LeagueMember
from app.models.market_player import MarketPlayer
from app.models.squad_player import SquadPlayer
from app.schemas.player_score import PlayerScoreResponse
from app.schemas.transfer_simulation import (
    TransferSimulationPlayer,
    TransferSimulationResponse,
)
from app.services.scoring.player_score_service import (
    PlayerScoreService,
)


class TransferSimulator:
    def __init__(self) -> None:
        self.score_service = PlayerScoreService()
        self._score_cache: dict[int, PlayerScoreResponse] = {}

    def clear_cache(self) -> None:
        """Elimina los scores almacenados en memoria."""

        self._score_cache.clear()

    def simulate(
        self,
        db: Session,
        *,
        league_member_id: int,
        squad_player_id: int,
        market_player_id: int,
    ) -> TransferSimulationResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        squad_player = (
            db.query(SquadPlayer)
            .options(
                joinedload(SquadPlayer.player),
            )
            .filter(
                SquadPlayer.id == squad_player_id,
                SquadPlayer.league_member_id == league_member_id,
            )
            .first()
        )

        if squad_player is None:
            return None

        market_player = (
            db.query(MarketPlayer)
            .options(
                joinedload(MarketPlayer.player),
            )
            .filter(
                MarketPlayer.id == market_player_id,
                MarketPlayer.league_id == league_member.league_id,
                MarketPlayer.status == "active",
            )
            .first()
        )

        if market_player is None:
            return None

        sold_player = squad_player.player
        purchased_player = market_player.player

        sold_score = self._get_cached_score(
            db=db,
            player_id=sold_player.id,
        )

        purchased_score = self._get_cached_score(
            db=db,
            player_id=purchased_player.id,
        )

        if sold_score is None or purchased_score is None:
            return None

        squad_entries = (
            db.query(SquadPlayer)
            .options(
                joinedload(SquadPlayer.player),
            )
            .filter(
                SquadPlayer.league_member_id == league_member_id
            )
            .all()
        )

        squad_scores: list[int] = []
        current_squad_value = 0

        for entry in squad_entries:
            player_score = self._get_cached_score(
                db=db,
                player_id=entry.player_id,
            )

            if player_score is not None:
                squad_scores.append(player_score.score)

            current_value = (
                entry.current_value
                if entry.current_value > 0
                else entry.player.price
            )

            current_squad_value += current_value

        current_average_score = self._average(
            squad_scores
        )

        projected_scores = list(squad_scores)

        try:
            sold_score_index = projected_scores.index(
                sold_score.score
            )

            projected_scores[sold_score_index] = (
                purchased_score.score
            )

        except ValueError:
            projected_scores.append(
                purchased_score.score
            )

        projected_average_score = self._average(
            projected_scores
        )

        sale_price = (
            squad_player.sell_price
            if squad_player.sell_price is not None
            else (
                squad_player.current_value
                if squad_player.current_value > 0
                else sold_player.price
            )
        )

        purchase_price = market_player.asking_price

        balance_after_transfer = (
            league_member.balance
            + sale_price
            - purchase_price
        )

        financially_viable = balance_after_transfer >= 0

        sold_value = (
            squad_player.current_value
            if squad_player.current_value > 0
            else sold_player.price
        )

        projected_squad_value = (
            current_squad_value
            - sold_value
            + purchased_player.price
        )

        score_change = round(
            projected_average_score
            - current_average_score,
            2,
        )

        same_position = (
            sold_player.position
            == purchased_player.position
        )

        decision, reasons = self._build_decision(
            financially_viable=financially_viable,
            same_position=same_position,
            score_change=score_change,
            sold_score=sold_score.score,
            purchased_score=purchased_score.score,
        )

        return TransferSimulationResponse(
            league_member_id=league_member.id,
            sold_player=TransferSimulationPlayer(
                player_id=sold_player.id,
                player_name=sold_player.name,
                position=sold_player.position,
                price=sale_price,
                score=sold_score.score,
                grade=sold_score.grade,
            ),
            purchased_player=TransferSimulationPlayer(
                player_id=purchased_player.id,
                player_name=purchased_player.name,
                position=purchased_player.position,
                price=purchase_price,
                score=purchased_score.score,
                grade=purchased_score.grade,
            ),
            current_balance=league_member.balance,
            sale_price=sale_price,
            purchase_price=purchase_price,
            balance_after_transfer=balance_after_transfer,
            current_squad_value=current_squad_value,
            projected_squad_value=projected_squad_value,
            current_average_score=current_average_score,
            projected_average_score=projected_average_score,
            score_change=score_change,
            financially_viable=financially_viable,
            same_position=same_position,
            decision=decision,
            reasons=reasons,
        )

    def _get_cached_score(
        self,
        db: Session,
        player_id: int,
    ) -> PlayerScoreResponse | None:
        cached_score = self._score_cache.get(player_id)

        if cached_score is not None:
            return cached_score

        player_score = self.score_service.get_player_score(
            db=db,
            player_id=player_id,
        )

        if player_score is not None:
            self._score_cache[player_id] = player_score

        return player_score

    @staticmethod
    def _average(values: list[int]) -> float:
        if not values:
            return 0.0

        return round(
            sum(values) / len(values),
            2,
        )

    @staticmethod
    def _build_decision(
        *,
        financially_viable: bool,
        same_position: bool,
        score_change: float,
        sold_score: int,
        purchased_score: int,
    ) -> tuple[str, list[str]]:
        reasons: list[str] = []

        if not financially_viable:
            reasons.append(
                "La operación dejaría el presupuesto en negativo."
            )

            return "reject", reasons

        reasons.append(
            "La operación es económicamente viable."
        )

        if purchased_score > sold_score:
            reasons.append(
                "El jugador comprado tiene mejor score "
                "que el jugador vendido."
            )

        elif purchased_score < sold_score:
            reasons.append(
                "El jugador comprado tiene peor score "
                "que el jugador vendido."
            )

        else:
            reasons.append(
                "Ambos jugadores tienen el mismo score."
            )

        if score_change > 0:
            reasons.append(
                "La puntuación media de la plantilla mejora."
            )

        elif score_change < 0:
            reasons.append(
                "La puntuación media de la plantilla empeora."
            )

        else:
            reasons.append(
                "La puntuación media de la plantilla no cambia."
            )

        if same_position:
            reasons.append(
                "El cambio mantiene el equilibrio por posición."
            )

        else:
            reasons.append(
                "Los jugadores ocupan posiciones diferentes."
            )

        if score_change > 0:
            return "accept", reasons

        return "reject", reasons