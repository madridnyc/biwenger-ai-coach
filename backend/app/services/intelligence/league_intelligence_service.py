from sqlalchemy.orm import Session, joinedload

from app.models.league import League
from app.models.league_member import LeagueMember
from app.schemas.league_intelligence import (
    LeagueIntelligenceResponse,
    LeagueIntelligenceSummary,
    LeagueMemberIntelligence,
)
from app.services.squad import SquadAnalysisService


class LeagueIntelligenceService:
    def __init__(self) -> None:
        self.squad_analysis_service = SquadAnalysisService()

    def get_league_intelligence(
        self,
        db: Session,
        *,
        league_id: int,
    ) -> LeagueIntelligenceResponse | None:
        league = (
            db.query(League)
            .options(
                joinedload(League.members).joinedload(
                    LeagueMember.user
                )
            )
            .filter(League.id == league_id)
            .first()
        )

        if league is None:
            return None

        analyzed_members: list[LeagueMemberIntelligence] = []

        for member in league.members:
            squad_analysis = (
                self.squad_analysis_service.get_squad_analysis(
                    db=db,
                    league_member_id=member.id,
                )
            )

            if squad_analysis is None:
                continue

            analyzed_members.append(
                LeagueMemberIntelligence(
                    position=0,
                    league_member_id=member.id,
                    user_id=member.user_id,
                    username=member.user.username,
                    team_name=member.team_name,
                    balance=member.balance,
                    squad_value=squad_analysis.squad_value,
                    total_wealth=squad_analysis.total_wealth,
                    players_count=squad_analysis.players_count,
                    injured_players_count=(
                        squad_analysis.injured_players_count
                    ),
                    average_score=squad_analysis.average_score,
                    overall_score=squad_analysis.overall_score,
                    rating=self._calculate_rating(
                        squad_analysis.overall_score
                    ),
                    ranking_position=member.ranking_position,
                    total_points=member.total_points,
                )
            )

        analyzed_members.sort(
            key=lambda item: (
                -item.overall_score,
                -item.total_points,
                -item.total_wealth,
                item.username.lower(),
            )
        )

        strategic_ranking = [
            member.model_copy(
                update={"position": position}
            )
            for position, member in enumerate(
                analyzed_members,
                start=1,
            )
        ]

        summary = self._build_summary(
            strategic_ranking
        )

        best_squad = (
            strategic_ranking[0]
            if strategic_ranking
            else None
        )

        weakest_squad = (
            min(
                strategic_ranking,
                key=lambda item: (
                    item.overall_score,
                    item.total_points,
                    item.total_wealth,
                ),
            )
            if strategic_ranking
            else None
        )

        richest_manager = (
            max(
                strategic_ranking,
                key=lambda item: (
                    item.balance,
                    item.overall_score,
                ),
            )
            if strategic_ranking
            else None
        )

        highest_wealth_manager = (
            max(
                strategic_ranking,
                key=lambda item: (
                    item.total_wealth,
                    item.overall_score,
                ),
            )
            if strategic_ranking
            else None
        )

        return LeagueIntelligenceResponse(
            league_id=league.id,
            league_name=league.name,
            current_matchday=league.current_matchday,
            summary=summary,
            best_squad=best_squad,
            weakest_squad=weakest_squad,
            richest_manager=richest_manager,
            highest_wealth_manager=highest_wealth_manager,
            strategic_ranking=strategic_ranking,
        )

    @staticmethod
    def _build_summary(
        members: list[LeagueMemberIntelligence],
    ) -> LeagueIntelligenceSummary:
        if not members:
            return LeagueIntelligenceSummary(
                members_count=0,
                players_count=0,
                total_squad_value=0,
                total_balances=0,
                total_wealth=0,
                average_squad_score=0.0,
                injured_players_count=0,
            )

        return LeagueIntelligenceSummary(
            members_count=len(members),
            players_count=sum(
                member.players_count
                for member in members
            ),
            total_squad_value=sum(
                member.squad_value
                for member in members
            ),
            total_balances=sum(
                member.balance
                for member in members
            ),
            total_wealth=sum(
                member.total_wealth
                for member in members
            ),
            average_squad_score=round(
                sum(
                    member.overall_score
                    for member in members
                )
                / len(members),
                2,
            ),
            injured_players_count=sum(
                member.injured_players_count
                for member in members
            ),
        )

    @staticmethod
    def _calculate_rating(
        overall_score: int,
    ) -> str:
        if overall_score >= 90:
            return "A+"

        if overall_score >= 80:
            return "A"

        if overall_score >= 70:
            return "B"

        if overall_score >= 60:
            return "C"

        if overall_score >= 50:
            return "D"

        return "E"