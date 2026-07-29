from sqlalchemy.orm import Session

from app.models.league import League
from app.schemas.league import LeagueCreate, LeagueUpdate


class LeagueRepository:
    def get_all(self, db: Session) -> list[League]:
        return db.query(League).all()

    def get_by_id(self, db: Session, league_id: int) -> League | None:
        return db.query(League).filter(League.id == league_id).first()

    def create(self, db: Session, data: LeagueCreate) -> League:
        league = League(**data.model_dump())

        db.add(league)
        db.commit()
        db.refresh(league)

        return league

    def update(
        self,
        db: Session,
        league: League,
        data: LeagueUpdate,
    ) -> League:
        update_data = data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(league, field, value)

        db.commit()
        db.refresh(league)

        return league

    def delete(self, db: Session, league: League) -> None:
        db.delete(league)
        db.commit()