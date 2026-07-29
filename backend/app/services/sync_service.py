from sqlalchemy.orm import Session

from app.models.competition import Competition
from app.models.player import Player
from app.models.team import Team
from app.providers.base import BiwengerProvider
from app.schemas.sync import SyncResponse


class SyncService:
    def __init__(self, provider: BiwengerProvider) -> None:
        self.provider = provider

    def synchronize(self, db: Session) -> SyncResponse:
        provider_data = self.provider.fetch_data()

        competitions_created = 0
        competitions_updated = 0
        teams_created = 0
        teams_updated = 0
        players_created = 0
        players_updated = 0

        competition = (
            db.query(Competition)
            .filter(Competition.name == provider_data.competition.name)
            .first()
        )

        if competition is None:
            competition = Competition(
                name=provider_data.competition.name,
                country=provider_data.competition.country,
                season=provider_data.competition.season,
            )

            db.add(competition)
            db.flush()

            competitions_created += 1
        else:
            competition.country = provider_data.competition.country
            competition.season = provider_data.competition.season

            competitions_updated += 1

        teams_by_external_id: dict[int, Team] = {}

        for team_data in provider_data.teams:
            team = (
                db.query(Team)
                .filter(Team.external_id == team_data.external_id)
                .first()
            )

            if team is None:
                team = Team(
                    external_id=team_data.external_id,
                    name=team_data.name,
                    short_name=team_data.short_name,
                    country=team_data.country,
                    logo_url=team_data.logo_url,
                    competition_id=competition.id,
                )

                db.add(team)
                db.flush()

                teams_created += 1
            else:
                team.name = team_data.name
                team.short_name = team_data.short_name
                team.country = team_data.country
                team.logo_url = team_data.logo_url
                team.competition_id = competition.id

                teams_updated += 1

            teams_by_external_id[team_data.external_id] = team

        for player_data in provider_data.players:
            team = teams_by_external_id.get(
                player_data.team_external_id
            )

            if team is None:
                continue

            player = (
                db.query(Player)
                .filter(Player.biwenger_id == player_data.external_id)
                .first()
            )

            if player is None:
                player = Player(
                    biwenger_id=player_data.external_id,
                    name=player_data.name,
                    team=team.name,
                    team_id=team.id,
                    position=player_data.position,
                    price=player_data.price,
                    points=player_data.points,
                    average_points=player_data.average_points,
                    injured=player_data.injured,
                    status=player_data.status,
                )

                db.add(player)

                players_created += 1
            else:
                player.name = player_data.name
                player.team = team.name
                player.team_id = team.id
                player.position = player_data.position
                player.price = player_data.price
                player.points = player_data.points
                player.average_points = player_data.average_points
                player.injured = player_data.injured
                player.status = player_data.status

                players_updated += 1

        db.commit()
        db.refresh(competition)

        return SyncResponse(
            competition_id=competition.id,
            competitions_created=competitions_created,
            competitions_updated=competitions_updated,
            teams_created=teams_created,
            teams_updated=teams_updated,
            players_created=players_created,
            players_updated=players_updated,
        )