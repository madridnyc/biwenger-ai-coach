from sqlalchemy.orm import Session

from app.models.player import Player

from app.schemas.player import (
    PlayerCreate,
    PlayerUpdate,
)

from app.repositories.player_repository import PlayerRepository


class PlayerService:

    def __init__(self, db: Session):
        self.repository = PlayerRepository(db)

    def get_players(self):
        return self.repository.get_all()

    def get_player(self, player_id: int):
        return self.repository.get_by_id(player_id)

    def create_player(self, data: PlayerCreate):

        player = Player(
            name=data.name,
            team=data.team,
            position=data.position,
            price=data.price,
            points=data.points,
            average_points=data.average_points,
            injured=data.injured,
        )

        return self.repository.create(player)

    def update_player(self, player_id: int, data: PlayerUpdate):

        player = self.repository.get_by_id(player_id)

        if not player:
            return None

        update_data = data.model_dump(exclude_unset=True)

        for key, value in update_data.items():
            setattr(player, key, value)

        return self.repository.update(player)

    def delete_player(self, player_id: int):

        player = self.repository.get_by_id(player_id)

        if not player:
            return False

        self.repository.delete(player)

        return True