from sqlalchemy.orm import Session

from app.models.competition import Competition
from app.schemas.competition import CompetitionCreate


class CompetitionRepository:

    def get_all(self, db: Session):
        return db.query(Competition).all()

    def get_by_id(self, db: Session, competition_id: int):
        return (
            db.query(Competition)
            .filter(Competition.id == competition_id)
            .first()
        )

    def create(self, db: Session, data: CompetitionCreate):

        competition = Competition(**data.model_dump())

        db.add(competition)
        db.commit()
        db.refresh(competition)

        return competition

    def delete(self, db: Session, competition_id: int):

        competition = self.get_by_id(db, competition_id)

        if competition:
            db.delete(competition)
            db.commit()

        return competition