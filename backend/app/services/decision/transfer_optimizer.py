from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.league_member import LeagueMember
from app.models.market_player import MarketPlayer
from app.models.squad_player import SquadPlayer
from app.schemas.transfer_optimization import (
    TransferOptimizationResponse,
)
from app.schemas.transfer_simulation import (
    TransferSimulationResponse,
)
from app.services.decision.transfer_simulator import (
    TransferSimulator,
)


class TransferOptimizer:
    def __init__(self) -> None:
        self.simulator = TransferSimulator()

    def optimize(
        self,
        db: Session,
        *,
        league_member_id: int,
        limit: int = 10,
        same_position_only: bool = True,
    ) -> TransferOptimizationResponse | None:
        league_member = db.get(
            LeagueMember,
            league_member_id,
        )

        if league_member is None:
            return None

        self.simulator.clear_cache()

        squad_players = (
            db.query(SquadPlayer)
            .filter(
                SquadPlayer.league_member_id
                == league_member_id
            )
            .order_by(
                SquadPlayer.id.asc(),
            )
            .all()
        )

        owned_player_ids = {
            squad_player.player_id
            for squad_player in squad_players
        }

        market_players = (
            db.query(MarketPlayer)
            .filter(
                MarketPlayer.league_id
                == league_member.league_id,
                MarketPlayer.status == "active",
            )
            .order_by(
                MarketPlayer.id.asc(),
            )
            .all()
        )

        eligible_market_players = [
            market_player
            for market_player in market_players
            if self._is_eligible_market_player(
                market_player=market_player,
                league_member_id=league_member_id,
                owned_player_ids=owned_player_ids,
            )
        ]

        combinations_evaluated = 0

        viable_results: list[
            TransferSimulationResponse
        ] = []

        evaluated_operations: set[
            tuple[int, int]
        ] = set()

        for squad_player in squad_players:
            for market_player in eligible_market_players:
                operation_key = (
                    squad_player.player_id,
                    market_player.player_id,
                )

                if operation_key in evaluated_operations:
                    continue

                evaluated_operations.add(
                    operation_key
                )

                if (
                    squad_player.player_id
                    == market_player.player_id
                ):
                    continue

                if (
                    same_position_only
                    and squad_player.player.position
                    != market_player.player.position
                ):
                    continue

                combinations_evaluated += 1

                simulation = self.simulator.simulate(
                    db=db,
                    league_member_id=league_member_id,
                    squad_player_id=squad_player.id,
                    market_player_id=market_player.id,
                )

                if simulation is None:
                    continue

                if not simulation.financially_viable:
                    continue

                if simulation.score_change <= 0:
                    continue

                if (
                    simulation.sold_player.player_id
                    == simulation.purchased_player.player_id
                ):
                    continue

                if (
                    simulation.purchased_player.player_id
                    in owned_player_ids
                ):
                    continue

                viable_results.append(
                    simulation
                )

        viable_results.sort(
            key=lambda item: (
                -item.score_change,
                -item.purchased_player.score,
                item.purchase_price,
                item.purchased_player.player_name.lower(),
            )
        )

        recommendations = viable_results[
            :limit
        ]

        return TransferOptimizationResponse(
            league_member_id=league_member.id,
            combinations_evaluated=(
                combinations_evaluated
            ),
            viable_combinations=len(
                viable_results
            ),
            limit=limit,
            same_position_only=(
                same_position_only
            ),
            recommendations=recommendations,
        )

    @staticmethod
    def _is_eligible_market_player(
        *,
        market_player: MarketPlayer,
        league_member_id: int,
        owned_player_ids: set[int],
    ) -> bool:
        """
        Determina si una entrada de mercado puede considerarse
        una oportunidad real de compra para el miembro analizado.
        """

        if market_player.status != "active":
            return False

        if market_player.player_id in owned_player_ids:
            return False

        if (
            market_player.seller_member_id
            == league_member_id
        ):
            return False

        return True