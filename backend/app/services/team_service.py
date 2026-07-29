from sqlalchemy.orm import Session

from app.models.team import Team
from app.repositories.team_repository import TeamRepository
from app.schemas.team import TeamCreate, TeamUpdate


class CompetitionNotFoundError(Exception):
    pass


class ExternalTeamIdAlreadyExistsError(Exception):
    pass


class TeamService:
    def __init__(self) -> None:
        self.repository = TeamRepository()

    def list_teams(self, db: Session) -> list[Team]:
        return self.repository.get_all(db)

    def get_team(self, db: Session, team_id: int) -> Team | None:
        return self.repository.get_by_id(db, team_id)

    def create_team(self, db: Session, data: TeamCreate) -> Team:
        competition = self.repository.get_competition(
            db,
            data.competition_id,
        )

        if competition is None:
            raise CompetitionNotFoundError

        if data.external_id is not None:
            existing_team = self.repository.get_by_external_id(
                db,
                data.external_id,
            )

            if existing_team is not None:
                raise ExternalTeamIdAlreadyExistsError

        return self.repository.create(db, data)

    def update_team(
        self,
        db: Session,
        team_id: int,
        data: TeamUpdate,
    ) -> Team | None:
        team = self.repository.get_by_id(db, team_id)

        if team is None:
            return None

        if data.competition_id is not None:
            competition = self.repository.get_competition(
                db,
                data.competition_id,
            )

            if competition is None:
                raise CompetitionNotFoundError

        if (
            data.external_id is not None
            and data.external_id != team.external_id
        ):
            existing_team = self.repository.get_by_external_id(
                db,
                data.external_id,
            )

            if existing_team is not None:
                raise ExternalTeamIdAlreadyExistsError

        return self.repository.update(db, team, data)

    def delete_team(self, db: Session, team_id: int) -> bool:
        team = self.repository.get_by_id(db, team_id)

        if team is None:
            return False

        self.repository.delete(db, team)
        return True