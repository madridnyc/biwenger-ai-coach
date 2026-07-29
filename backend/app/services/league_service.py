from sqlalchemy.orm import Session

from app.models.league import League
from app.repositories.league_repository import LeagueRepository
from app.schemas.league import LeagueCreate, LeagueUpdate


class LeagueService:
    def __init__(self) -> None:
        self.repository = LeagueRepository()

    def list_leagues(self, db: Session) -> list[League]:
        return self.repository.get_all(db)

    def get_league(self, db: Session, league_id: int) -> League | None:
        return self.repository.get_by_id(db, league_id)

    def create_league(self, db: Session, data: LeagueCreate) -> League:
        return self.repository.create(db, data)

    def update_league(
        self,
        db: Session,
        league_id: int,
        data: LeagueUpdate,
    ) -> League | None:
        league = self.repository.get_by_id(db, league_id)

        if league is None:
            return None

        return self.repository.update(db, league, data)

    def delete_league(self, db: Session, league_id: int) -> bool:
        league = self.repository.get_by_id(db, league_id)

        if league is None:
            return False

        self.repository.delete(db, league)
        return True