from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models.league_member import LeagueMember
from app.models.rival_profile import RivalProfile
from app.models.transfer import Transfer


class RivalProfileBuilder:
    ACTIVITY_REFERENCE_TRANSFERS = 20
    SPENDING_REFERENCE_PRICE = 20_000_000
    LIQUIDITY_REFERENCE_BALANCE = 20_000_000
    CONFIDENCE_REFERENCE_TRANSFERS = 10

    def build_for_member(
        self,
        db: Session,
        *,
        league_member_id: int,
    ) -> RivalProfile | None:
        member = db.get(
            LeagueMember,
            league_member_id,
        )

        if member is None:
            return None

        transfers = (
            db.query(Transfer)
            .options(
                joinedload(Transfer.player),
            )
            .filter(
                or_(
                    Transfer.buyer_member_id
                    == league_member_id,
                    Transfer.seller_member_id
                    == league_member_id,
                )
            )
            .order_by(
                Transfer.executed_at.asc(),
                Transfer.id.asc(),
            )
            .all()
        )

        purchases = [
            transfer
            for transfer in transfers
            if transfer.buyer_member_id
            == league_member_id
        ]

        sales = [
            transfer
            for transfer in transfers
            if transfer.seller_member_id
            == league_member_id
        ]

        transfers_count = len(transfers)
        purchases_count = len(purchases)
        sales_count = len(sales)

        total_purchase_spending = sum(
            transfer.price
            for transfer in purchases
        )

        total_sales_income = sum(
            transfer.price
            for transfer in sales
        )

        average_purchase_price = self._safe_average(
            total=total_purchase_spending,
            count=purchases_count,
        )

        average_sale_price = self._safe_average(
            total=total_sales_income,
            count=sales_count,
        )

        activity_level = self._normalize(
            transfers_count,
            self.ACTIVITY_REFERENCE_TRANSFERS,
        )

        spending_index = self._normalize(
            average_purchase_price,
            self.SPENDING_REFERENCE_PRICE,
        )

        liquidity_index = self._normalize(
            max(member.balance, 0),
            self.LIQUIDITY_REFERENCE_BALANCE,
        )

        purchase_ratio = (
            purchases_count / transfers_count
            if transfers_count > 0
            else 0.0
        )

        aggressiveness = self._calculate_aggressiveness(
            activity_level=activity_level,
            spending_index=spending_index,
            purchase_ratio=purchase_ratio,
        )

        risk_index = self._calculate_risk_index(
            spending_index=spending_index,
            liquidity_index=liquidity_index,
            purchase_ratio=purchase_ratio,
        )

        speculation_index = self._calculate_speculation_index(
            purchases_count=purchases_count,
            sales_count=sales_count,
            total_purchase_spending=total_purchase_spending,
            total_sales_income=total_sales_income,
            activity_level=activity_level,
        )

        preferred_position = self._calculate_preferred_position(
            purchases
        )

        confidence = self._normalize(
            transfers_count,
            self.CONFIDENCE_REFERENCE_TRANSFERS,
        )

        profile_type = self._classify_profile(
            transfers_count=transfers_count,
            activity_level=activity_level,
            aggressiveness=aggressiveness,
            liquidity_index=liquidity_index,
            speculation_index=speculation_index,
        )

        now = datetime.now(timezone.utc)

        profile = (
            db.query(RivalProfile)
            .filter(
                RivalProfile.league_member_id
                == league_member_id
            )
            .first()
        )

        if profile is None:
            profile = RivalProfile(
                league_member_id=league_member_id,
            )

            db.add(profile)

        profile.transfers_count = transfers_count
        profile.purchases_count = purchases_count
        profile.sales_count = sales_count

        profile.total_purchase_spending = (
            total_purchase_spending
        )
        profile.total_sales_income = total_sales_income

        profile.average_purchase_price = (
            average_purchase_price
        )
        profile.average_sale_price = average_sale_price

        profile.aggressiveness = aggressiveness
        profile.activity_level = activity_level
        profile.spending_index = spending_index
        profile.liquidity_index = liquidity_index
        profile.risk_index = risk_index
        profile.speculation_index = speculation_index

        profile.preferred_position = preferred_position
        profile.profile_type = profile_type

        profile.confidence = confidence
        profile.analyzed_transfers_count = transfers_count

        profile.first_transfer_at = (
            transfers[0].executed_at
            if transfers
            else None
        )

        profile.last_transfer_at = (
            transfers[-1].executed_at
            if transfers
            else None
        )

        profile.calculated_at = now

        db.commit()
        db.refresh(profile)

        return profile

    def build_for_league(
        self,
        db: Session,
        *,
        league_id: int,
    ) -> list[RivalProfile]:
        members = (
            db.query(LeagueMember)
            .filter(
                LeagueMember.league_id == league_id
            )
            .order_by(LeagueMember.id.asc())
            .all()
        )

        profiles: list[RivalProfile] = []

        for member in members:
            profile = self.build_for_member(
                db=db,
                league_member_id=member.id,
            )

            if profile is not None:
                profiles.append(profile)

        return profiles

    def build_all(
        self,
        db: Session,
    ) -> list[RivalProfile]:
        members = (
            db.query(LeagueMember)
            .order_by(LeagueMember.id.asc())
            .all()
        )

        profiles: list[RivalProfile] = []

        for member in members:
            profile = self.build_for_member(
                db=db,
                league_member_id=member.id,
            )

            if profile is not None:
                profiles.append(profile)

        return profiles

    @staticmethod
    def _safe_average(
        *,
        total: int,
        count: int,
    ) -> float:
        if count == 0:
            return 0.0

        return round(
            total / count,
            2,
        )

    @staticmethod
    def _normalize(
        value: float | int,
        reference: float | int,
    ) -> float:
        if reference <= 0:
            return 0.0

        normalized = value / reference

        return round(
            max(
                0.0,
                min(1.0, normalized),
            ),
            2,
        )

    @staticmethod
    def _calculate_aggressiveness(
        *,
        activity_level: float,
        spending_index: float,
        purchase_ratio: float,
    ) -> float:
        result = (
            activity_level * 0.50
            + spending_index * 0.30
            + purchase_ratio * 0.20
        )

        return round(
            max(0.0, min(1.0, result)),
            2,
        )

    @staticmethod
    def _calculate_risk_index(
        *,
        spending_index: float,
        liquidity_index: float,
        purchase_ratio: float,
    ) -> float:
        low_liquidity_factor = 1.0 - liquidity_index

        result = (
            spending_index * 0.45
            + low_liquidity_factor * 0.35
            + purchase_ratio * 0.20
        )

        return round(
            max(0.0, min(1.0, result)),
            2,
        )

    @staticmethod
    def _calculate_speculation_index(
        *,
        purchases_count: int,
        sales_count: int,
        total_purchase_spending: int,
        total_sales_income: int,
        activity_level: float,
    ) -> float:
        if purchases_count == 0 or sales_count == 0:
            return 0.0

        turnover_balance = min(
            sales_count / purchases_count,
            1.0,
        )

        profitability_factor = 0.0

        if total_purchase_spending > 0:
            profitability_factor = min(
                total_sales_income
                / total_purchase_spending,
                1.0,
            )

        result = (
            turnover_balance * 0.40
            + profitability_factor * 0.35
            + activity_level * 0.25
        )

        return round(
            max(0.0, min(1.0, result)),
            2,
        )

    @staticmethod
    def _calculate_preferred_position(
        purchases: list[Transfer],
    ) -> str | None:
        position_counts = Counter(
            transfer.player.position
            for transfer in purchases
            if transfer.player is not None
        )

        if not position_counts:
            return None

        highest_count = max(
            position_counts.values()
        )

        preferred_positions = sorted(
            position
            for position, count
            in position_counts.items()
            if count == highest_count
        )

        return preferred_positions[0]

    @staticmethod
    def _classify_profile(
        *,
        transfers_count: int,
        activity_level: float,
        aggressiveness: float,
        liquidity_index: float,
        speculation_index: float,
    ) -> str:
        if transfers_count == 0:
            return "unknown"

        if (
            speculation_index >= 0.65
            and activity_level >= 0.40
        ):
            return "speculator"

        if aggressiveness >= 0.60:
            return "aggressive"

        if (
            liquidity_index >= 0.70
            and activity_level < 0.30
        ):
            return "saver"

        if activity_level < 0.25:
            return "conservative"

        return "balanced"