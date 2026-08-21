from collections import Counter

from sqlalchemy.orm import Session, joinedload

from app.models.league import League
from app.models.league_member import LeagueMember
from app.models.market_player import MarketPlayer
from app.models.rival_profile import RivalProfile
from app.models.squad_player import SquadPlayer
from app.schemas.league_market_intelligence import (
    BidThreatLevel,
    LeagueMarketIntelligenceResponse,
    LeagueMarketIntelligenceSummary,
    MarketPlayerIntelligence,
    MarketPressureLevel,
    ProbableBidder,
)
from app.services.intelligence.rival_profile_builder import (
    RivalProfileBuilder,
)


class LeagueMarketIntelligenceService:
    MINIMUM_POSITION_COUNTS = {
        "goalkeeper": 2,
        "defender": 5,
        "midfielder": 5,
        "forward": 3,
    }

    PROFILE_BID_MULTIPLIERS = {
        "aggressive": 1.25,
        "speculator": 1.18,
        "balanced": 1.10,
        "conservative": 1.04,
        "saver": 1.02,
        "unknown": 1.00,
    }

    def __init__(self) -> None:
        self.rival_profile_builder = RivalProfileBuilder()

    def get_market_intelligence(
        self,
        db: Session,
        *,
        league_id: int,
    ) -> LeagueMarketIntelligenceResponse | None:
        league = (
            db.query(League)
            .options(
                joinedload(League.members).joinedload(
                    LeagueMember.user
                ),
                joinedload(League.members)
                .joinedload(LeagueMember.squad_players)
                .joinedload(SquadPlayer.player),
                joinedload(League.members).joinedload(
                    LeagueMember.rival_profile
                ),
            )
            .filter(League.id == league_id)
            .first()
        )

        if league is None:
            return None

        self.rival_profile_builder.build_for_league(
            db=db,
            league_id=league_id,
        )

        db.expire_all()

        league = (
            db.query(League)
            .options(
                joinedload(League.members).joinedload(
                    LeagueMember.user
                ),
                joinedload(League.members)
                .joinedload(LeagueMember.squad_players)
                .joinedload(SquadPlayer.player),
                joinedload(League.members).joinedload(
                    LeagueMember.rival_profile
                ),
            )
            .filter(League.id == league_id)
            .first()
        )

        if league is None:
            return None

        market_entries = (
            db.query(MarketPlayer)
            .options(
                joinedload(MarketPlayer.player),
            )
            .filter(
                MarketPlayer.league_id == league_id,
                MarketPlayer.status == "active",
            )
            .order_by(
                MarketPlayer.asking_price.desc(),
                MarketPlayer.id.asc(),
            )
            .all()
        )

        analyzed_players = [
            self._analyze_market_player(
                market_entry=market_entry,
                league_members=league.members,
            )
            for market_entry in market_entries
        ]

        analyzed_players.sort(
            key=lambda item: (
                -item.urgency_score,
                -item.critical_threat_bidders_count,
                -item.high_threat_bidders_count,
                -item.interested_managers_count,
                item.player_name.lower(),
            )
        )

        return LeagueMarketIntelligenceResponse(
            league_id=league.id,
            league_name=league.name,
            summary=self._build_summary(
                analyzed_players
            ),
            market_players=analyzed_players,
        )

    def _analyze_market_player(
        self,
        *,
        market_entry: MarketPlayer,
        league_members: list[LeagueMember],
    ) -> MarketPlayerIntelligence:
        player = market_entry.player

        probable_bidders: list[ProbableBidder] = []

        for member in league_members:
            if (
                market_entry.seller_member_id is not None
                and member.id == market_entry.seller_member_id
            ):
                continue

            if member.balance < market_entry.asking_price:
                continue

            position_counts = Counter(
                squad_player.player.position
                for squad_player in member.squad_players
            )

            current_position_count = position_counts.get(
                player.position,
                0,
            )

            positional_need = (
                current_position_count
                < self.MINIMUM_POSITION_COUNTS.get(
                    player.position,
                    0,
                )
            )

            profile = member.rival_profile

            bid_probability = self._calculate_bid_probability(
                member=member,
                profile=profile,
                asking_price=market_entry.asking_price,
                positional_need=positional_need,
            )

            threat_level = self._calculate_threat_level(
                bid_probability
            )

            probable_maximum_bid = (
                self._calculate_probable_maximum_bid(
                    member=member,
                    profile=profile,
                    asking_price=market_entry.asking_price,
                    bid_probability=bid_probability,
                )
            )

            probable_bidders.append(
                ProbableBidder(
                    league_member_id=member.id,
                    username=member.user.username,
                    team_name=member.team_name,
                    balance=member.balance,
                    can_afford=True,
                    positional_need=positional_need,
                    current_players_in_position=(
                        current_position_count
                    ),
                    profile_type=(
                        profile.profile_type
                        if profile is not None
                        else "unknown"
                    ),
                    profile_confidence=(
                        profile.confidence
                        if profile is not None
                        else 0.0
                    ),
                    aggressiveness=(
                        profile.aggressiveness
                        if profile is not None
                        else 0.0
                    ),
                    activity_level=(
                        profile.activity_level
                        if profile is not None
                        else 0.0
                    ),
                    spending_index=(
                        profile.spending_index
                        if profile is not None
                        else 0.0
                    ),
                    liquidity_index=(
                        profile.liquidity_index
                        if profile is not None
                        else 0.0
                    ),
                    risk_index=(
                        profile.risk_index
                        if profile is not None
                        else 0.0
                    ),
                    bid_probability=bid_probability,
                    threat_level=threat_level,
                    probable_maximum_bid=probable_maximum_bid,
                    explanation=self._build_bidder_explanation(
                        profile=profile,
                        positional_need=positional_need,
                        bid_probability=bid_probability,
                        threat_level=threat_level,
                    ),
                )
            )

        probable_bidders.sort(
            key=lambda bidder: (
                -bidder.bid_probability,
                -bidder.probable_maximum_bid,
                not bidder.positional_need,
                bidder.username.lower(),
            )
        )

        affordable_count = len(probable_bidders)

        interested_count = sum(
            bidder.positional_need
            for bidder in probable_bidders
        )

        high_threat_count = sum(
            bidder.threat_level == "high"
            for bidder in probable_bidders
        )

        critical_threat_count = sum(
            bidder.threat_level == "critical"
            for bidder in probable_bidders
        )

        average_bid_probability = (
            sum(
                bidder.bid_probability
                for bidder in probable_bidders
            )
            / affordable_count
            if affordable_count > 0
            else 0.0
        )

        urgency_score = self._calculate_urgency_score(
            affordable_count=affordable_count,
            interested_count=interested_count,
            high_threat_count=high_threat_count,
            critical_threat_count=critical_threat_count,
            average_bid_probability=average_bid_probability,
        )

        pressure_level = self._calculate_pressure_level(
            urgency_score
        )

        return MarketPlayerIntelligence(
            market_player_id=market_entry.id,
            player_id=player.id,
            player_name=player.name,
            position=player.position,
            asking_price=market_entry.asking_price,
            seller_member_id=market_entry.seller_member_id,
            affordable_managers_count=affordable_count,
            interested_managers_count=interested_count,
            high_threat_bidders_count=high_threat_count,
            critical_threat_bidders_count=(
                critical_threat_count
            ),
            pressure_level=pressure_level,
            urgency_score=urgency_score,
            recommendation=self._build_recommendation(
                pressure_level=pressure_level,
                affordable_count=affordable_count,
                interested_count=interested_count,
                high_threat_count=high_threat_count,
                critical_threat_count=(
                    critical_threat_count
                ),
            ),
            probable_bidders=probable_bidders,
        )

    @staticmethod
    def _calculate_bid_probability(
        *,
        member: LeagueMember,
        profile: RivalProfile | None,
        asking_price: int,
        positional_need: bool,
    ) -> float:
        affordability_ratio = min(
            member.balance / max(asking_price, 1),
            2.0,
        )

        affordability_score = min(
            affordability_ratio / 2,
            1.0,
        )

        positional_need_score = (
            1.0
            if positional_need
            else 0.25
        )

        if profile is None:
            profile_behavior_score = 0.20
            profile_confidence = 0.0
        else:
            profile_behavior_score = (
                profile.aggressiveness * 0.40
                + profile.activity_level * 0.25
                + profile.spending_index * 0.20
                + profile.risk_index * 0.15
            )

            profile_confidence = profile.confidence

        weighted_profile_score = (
            profile_behavior_score
            * profile_confidence
            + 0.30
            * (1.0 - profile_confidence)
        )

        probability = (
            affordability_score * 0.30
            + positional_need_score * 0.35
            + weighted_profile_score * 0.35
        )

        return round(
            max(0.0, min(1.0, probability)),
            2,
        )

    @staticmethod
    def _calculate_threat_level(
        bid_probability: float,
    ) -> BidThreatLevel:
        if bid_probability >= 0.80:
            return "critical"

        if bid_probability >= 0.60:
            return "high"

        if bid_probability >= 0.35:
            return "medium"

        return "low"

    def _calculate_probable_maximum_bid(
        self,
        *,
        member: LeagueMember,
        profile: RivalProfile | None,
        asking_price: int,
        bid_probability: float,
    ) -> int:
        profile_type = (
            profile.profile_type
            if profile is not None
            else "unknown"
        )

        profile_multiplier = (
            self.PROFILE_BID_MULTIPLIERS.get(
                profile_type,
                1.0,
            )
        )

        probability_multiplier = (
            1.0 + bid_probability * 0.10
        )

        probable_bid = int(
            asking_price
            * profile_multiplier
            * probability_multiplier
        )

        return min(
            probable_bid,
            max(member.balance, 0),
        )

    @staticmethod
    def _build_bidder_explanation(
        *,
        profile: RivalProfile | None,
        positional_need: bool,
        bid_probability: float,
        threat_level: BidThreatLevel,
    ) -> str:
        reasons: list[str] = []

        if positional_need:
            reasons.append(
                "Necesita reforzar esta posición."
            )
        else:
            reasons.append(
                "No presenta una necesidad posicional clara."
            )

        if profile is None or profile.confidence == 0:
            reasons.append(
                "Todavía no existe suficiente historial "
                "para conocer bien su comportamiento."
            )
        else:
            reasons.append(
                f"Su perfil es {profile.profile_type} "
                f"con una confianza de "
                f"{round(profile.confidence * 100)} %."
            )

            if profile.aggressiveness >= 0.60:
                reasons.append(
                    "Suele actuar de forma agresiva "
                    "en el mercado."
                )

            if profile.activity_level >= 0.50:
                reasons.append(
                    "Mantiene una actividad elevada."
                )

        reasons.append(
            f"Probabilidad estimada de puja: "
            f"{round(bid_probability * 100)} % "
            f"({threat_level})."
        )

        return " ".join(reasons)

    @staticmethod
    def _calculate_urgency_score(
        *,
        affordable_count: int,
        interested_count: int,
        high_threat_count: int,
        critical_threat_count: int,
        average_bid_probability: float,
    ) -> float:
        affordability_score = min(
            affordable_count / 5,
            1.0,
        )

        interest_score = min(
            interested_count / 3,
            1.0,
        )

        threat_score = min(
            (
                high_threat_count
                + critical_threat_count * 2
            )
            / 5,
            1.0,
        )

        urgency = (
            affordability_score * 0.20
            + interest_score * 0.25
            + threat_score * 0.30
            + average_bid_probability * 0.25
        )

        return round(
            urgency * 100,
            2,
        )

    @staticmethod
    def _calculate_pressure_level(
        urgency_score: float,
    ) -> MarketPressureLevel:
        if urgency_score >= 80:
            return "critical"

        if urgency_score >= 60:
            return "high"

        if urgency_score >= 30:
            return "medium"

        return "low"

    @staticmethod
    def _build_recommendation(
        *,
        pressure_level: MarketPressureLevel,
        affordable_count: int,
        interested_count: int,
        high_threat_count: int,
        critical_threat_count: int,
    ) -> str:
        if pressure_level == "critical":
            return (
                "Puja cuanto antes: existe una amenaza "
                "muy alta de perder este fichaje."
            )

        if critical_threat_count > 0:
            return (
                "Existe al menos un rival con una probabilidad "
                "crítica de pujar. Conviene actuar pronto."
            )

        if pressure_level == "high":
            return (
                "Conviene pujar pronto porque existen "
                "rivales con una amenaza relevante."
            )

        if high_threat_count > 0:
            return (
                "Hay rivales activos y agresivos. No conviene "
                "esperar demasiado para realizar la puja."
            )

        if pressure_level == "medium":
            return (
                "Puedes estudiar la operación, aunque otros "
                "mánagers disponen de capacidad para competir."
            )

        if affordable_count == 0:
            return (
                "La competencia es muy baja porque ningún rival "
                "dispone actualmente de saldo suficiente."
            )

        if interested_count == 0:
            return (
                "Hay rivales con saldo, pero ninguno presenta "
                "una necesidad clara en esta posición."
            )

        return (
            "La presión del mercado es baja y no es necesario "
            "precipitar la puja."
        )

    @staticmethod
    def _build_summary(
        players: list[MarketPlayerIntelligence],
    ) -> LeagueMarketIntelligenceSummary:
        if not players:
            return LeagueMarketIntelligenceSummary(
                active_market_players=0,
                high_pressure_players=0,
                critical_pressure_players=0,
                average_competitors=0.0,
                average_high_threat_bidders=0.0,
            )

        return LeagueMarketIntelligenceSummary(
            active_market_players=len(players),
            high_pressure_players=sum(
                player.pressure_level == "high"
                for player in players
            ),
            critical_pressure_players=sum(
                player.pressure_level == "critical"
                for player in players
            ),
            average_competitors=round(
                sum(
                    player.affordable_managers_count
                    for player in players
                )
                / len(players),
                2,
            ),
            average_high_threat_bidders=round(
                sum(
                    player.high_threat_bidders_count
                    + player.critical_threat_bidders_count
                    for player in players
                )
                / len(players),
                2,
            ),
        )