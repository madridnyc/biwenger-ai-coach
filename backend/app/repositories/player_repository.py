from sqlalchemy.orm import Session

from app.models.player import Player


class PlayerRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_all(self):
        return self.db.query(Player).all()

    def get_by_id(self, player_id: int):
        return self.db.query(Player).filter(Player.id == player_id).first()

    def create(self, player: Player):
        self.db.add(player)
        self.db.commit()
        self.db.refresh(player)
        return player

    def update(self, player: Player):
        self.db.commit()
        self.db.refresh(player)
        return player

    def delete(self, player: Player):
        self.db.delete(player)
        self.db.commit()