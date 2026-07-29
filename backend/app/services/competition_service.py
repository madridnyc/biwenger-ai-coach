from sqlalchemy.orm import Session

from app.repositories.competition_repository import CompetitionRepository


class CompetitionService:

    def __init__(self):
        self.repository = CompetitionRepository()

    def list(self, db: Session):
        return self.repository.get_all(db)

    def get(self, db: Session, competition_id: int):
        return self.repository.get_by_id(db, competition_id)

    def create(self, db: Session, data):
        return self.repository.create(db, data)

    def delete(self, db: Session, competition_id: int):
        return self.repository.delete(db, competition_id)