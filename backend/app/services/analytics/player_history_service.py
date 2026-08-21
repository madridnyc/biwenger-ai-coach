from sqlalchemy.orm import Session, joinedload

from app.models.league_member import LeagueMember
from app.models.player import Player
from app.models.player_snapshot import PlayerSnapshot
from app.models.transfer import Transfer
from app.schemas.player_history import (
    PlayerHistoryResponse,
    PlayerPriceHistoryPoint,
    PlayerTransferHistoryItem,
)


class PlayerHistoryService:
    def __init__(self, db: Session):
        self.db = db

    def get_player_history(
        self,
        player_id: int,
    ) -> PlayerHistoryResponse | None:
        player = (
            self.db.query(Player)
            .filter(
                Player.id == player_id,
            )
            .first()
        )

        if player is None:
            return None

        snapshots = (
            self.db.query(PlayerSnapshot)
            .filter(
                PlayerSnapshot.player_id
                == player_id,
            )
            .order_by(
                PlayerSnapshot.captured_at.asc(),
                PlayerSnapshot.id.asc(),
            )
            .all()
        )

        transfers = (
            self.db.query(Transfer)
            .options(
                joinedload(
                    Transfer.buyer_member,
                ),
                joinedload(
                    Transfer.seller_member,
                ),
            )
            .filter(
                Transfer.player_id
                == player_id,
            )
            .order_by(
                Transfer.executed_at.asc(),
                Transfer.id.asc(),
            )
            .all()
        )

        price_history = [
            PlayerPriceHistoryPoint(
                captured_at=snapshot.captured_at,
                price=max(
                    0,
                    snapshot.price,
                ),
                fantasy_price=max(
                    0,
                    snapshot.fantasy_price,
                ),
                price_increment=(
                    snapshot.price_increment
                ),
            )
            for snapshot in snapshots
        ]

        transfer_history = [
            PlayerTransferHistoryItem(
                id=transfer.id,
                executed_at=transfer.executed_at,
                price=max(
                    0,
                    transfer.price,
                ),
                transfer_type=(
                    transfer.transfer_type
                ),
                buyer_name=self._get_member_name(
                    transfer.buyer_member,
                    fallback="Mercado",
                ),
                seller_name=self._get_member_name(
                    transfer.seller_member,
                    fallback="Mercado",
                ),
            )
            for transfer in transfers
        ]

        return PlayerHistoryResponse(
            player_id=player.id,
            player_name=player.name,
            price_history=price_history,
            transfers=transfer_history,
        )

    @staticmethod
    def _get_member_name(
        member: LeagueMember | None,
        fallback: str,
    ) -> str:
        if member is None:
            return fallback

        if (
            member.team_name
            and member.team_name.strip()
        ):
            return member.team_name.strip()

        return f"Mánager {member.id}"