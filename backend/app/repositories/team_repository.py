from sqlalchemy.orm import Session

from app.models.competition import Competition
from app.models.team import Team
from app.schemas.team import TeamCreate, TeamUpdate


class TeamRepository:
    def get_all(self, db: Session) -> list[Team]:
        return db.query(Team).order_by(Team.name).all()

    def get_by_id(self, db: Session, team_id: int) -> Team | None:
        return db.query(Team).filter(Team.id == team_id).first()

    def get_competition(
        self,
        db: Session,
        competition_id: int,
    ) -> Competition | None:
        return (
            db.query(Competition)
            .filter(Competition.id == competition_id)
            .first()
        )

    def get_by_external_id(
        self,
        db: Session,
        external_id: int,
    ) -> Team | None:
        return (
            db.query(Team)
            .filter(Team.external_id == external_id)
            .first()
        )

    def create(self, db: Session, data: TeamCreate) -> Team:
        team = Team(**data.model_dump())

        db.add(team)
        db.commit()
        db.refresh(team)

        return team

    def update(
        self,
        db: Session,
        team: Team,
        data: TeamUpdate,
    ) -> Team:
        update_data = data.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(team, field, value)

        db.commit()
        db.refresh(team)

        return team

    def delete(self, db: Session, team: Team) -> None:
        db.delete(team)
        db.commit()