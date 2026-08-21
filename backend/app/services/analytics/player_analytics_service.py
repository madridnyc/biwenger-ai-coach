from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.player import Player
from app.models.player_snapshot import PlayerSnapshot
from app.schemas.player_analytics import PlayerAnalyticsResponse


class PlayerAnalyticsService:
    REGULAR_SEASON_MATCHES = 38

    def get_player_analytics(
        self,
        db: Session,
        player_id: int,
    ) -> PlayerAnalyticsResponse | None:
        player = db.get(
            Player,
            player_id,
        )

        if player is None:
            return None

        snapshots = (
            db.query(PlayerSnapshot)
            .filter(
                PlayerSnapshot.player_id == player_id
            )
            .order_by(
                PlayerSnapshot.captured_at.asc(),
                PlayerSnapshot.id.asc(),
            )
            .all()
        )

        if not snapshots:
            return self._build_without_snapshots(
                player
            )

        first_snapshot = snapshots[0]
        current_snapshot = snapshots[-1]

        previous_snapshot = (
            snapshots[-2]
            if len(snapshots) >= 2
            else None
        )

        previous_price = (
            previous_snapshot.price
            if previous_snapshot is not None
            else None
        )

        price_change = self._calculate_change(
            current_value=current_snapshot.price,
            previous_value=previous_price,
        )

        price_change_percentage = (
            self._calculate_percentage_change(
                current_value=current_snapshot.price,
                previous_value=previous_price,
            )
        )

        prices = [
            snapshot.price
            for snapshot in snapshots
        ]

        price_change_total = self._calculate_change(
            current_value=current_snapshot.price,
            previous_value=first_snapshot.price,
        )

        price_change_total_percentage = (
            self._calculate_percentage_change(
                current_value=current_snapshot.price,
                previous_value=first_snapshot.price,
            )
        )

        has_current_performance = (
            self._has_current_performance(
                current_points=current_snapshot.points,
                current_average_points=(
                    current_snapshot.average_points
                ),
                matches_played=(
                    current_snapshot.matches_played
                ),
            )
        )

        (
            data_phase,
            data_confidence,
        ) = self._calculate_data_phase(
            matches_played=current_snapshot.matches_played,
            snapshots_count=len(snapshots),
            has_current_performance=has_current_performance,
        )

        effective_average_points = (
            self._calculate_effective_average_points(
                current_average_points=(
                    current_snapshot.average_points
                ),
                previous_season_points=(
                    current_snapshot.previous_season_points
                ),
                matches_played=(
                    current_snapshot.matches_played
                ),
                has_current_performance=(
                    has_current_performance
                ),
            )
        )

        effective_points = (
            self._calculate_effective_points(
                current_points=current_snapshot.points,
                previous_season_points=(
                    current_snapshot.previous_season_points
                ),
                matches_played=(
                    current_snapshot.matches_played
                ),
                has_current_performance=(
                    has_current_performance
                ),
            )
        )

        effective_points_per_million = (
            self._calculate_points_per_million(
                points=effective_points,
                price=current_snapshot.price,
            )
        )

        trend = self._calculate_trend(
            price_change=price_change,
            price_increment=(
                current_snapshot.price_increment
            ),
        )

        return PlayerAnalyticsResponse(
            player_id=player.id,
            player_name=player.name,
            current_price=current_snapshot.price,
            previous_price=previous_price,
            price_change=price_change,
            price_change_percentage=(
                price_change_percentage
            ),
            highest_price=max(prices),
            lowest_price=min(prices),
            price_change_total=price_change_total,
            price_change_total_percentage=(
                price_change_total_percentage
            ),
            current_points=current_snapshot.points,
            current_average_points=(
                current_snapshot.average_points
            ),
            matches_played=(
                current_snapshot.matches_played
            ),
            previous_season_points=(
                current_snapshot.previous_season_points
            ),
            price_increment=(
                current_snapshot.price_increment
            ),
            effective_points=effective_points,
            effective_average_points=(
                effective_average_points
            ),
            effective_points_per_million=(
                effective_points_per_million
            ),
            points_per_million=(
                self._calculate_points_per_million(
                    points=current_snapshot.points,
                    price=current_snapshot.price,
                )
            ),
            trend=trend,
            data_phase=data_phase,
            data_confidence=data_confidence,
            status=current_snapshot.status,
            status_info=current_snapshot.status_info,
            snapshots_count=len(snapshots),
        )

    def _build_without_snapshots(
        self,
        player: Player,
    ) -> PlayerAnalyticsResponse:
        has_current_performance = (
            self._has_current_performance(
                current_points=player.points,
                current_average_points=(
                    player.average_points
                ),
                matches_played=player.matches_played,
            )
        )

        (
            data_phase,
            data_confidence,
        ) = self._calculate_data_phase(
            matches_played=player.matches_played,
            snapshots_count=0,
            has_current_performance=has_current_performance,
        )

        effective_average_points = (
            self._calculate_effective_average_points(
                current_average_points=(
                    player.average_points
                ),
                previous_season_points=(
                    player.previous_season_points
                ),
                matches_played=player.matches_played,
                has_current_performance=(
                    has_current_performance
                ),
            )
        )

        effective_points = (
            self._calculate_effective_points(
                current_points=player.points,
                previous_season_points=(
                    player.previous_season_points
                ),
                matches_played=player.matches_played,
                has_current_performance=(
                    has_current_performance
                ),
            )
        )

        return PlayerAnalyticsResponse(
            player_id=player.id,
            player_name=player.name,
            current_price=player.price,
            previous_price=None,
            price_change=None,
            price_change_percentage=None,
            highest_price=player.price,
            lowest_price=player.price,
            price_change_total=None,
            price_change_total_percentage=None,
            current_points=player.points,
            current_average_points=(
                player.average_points
            ),
            matches_played=player.matches_played,
            previous_season_points=(
                player.previous_season_points
            ),
            price_increment=player.price_increment,
            effective_points=effective_points,
            effective_average_points=(
                effective_average_points
            ),
            effective_points_per_million=(
                self._calculate_points_per_million(
                    points=effective_points,
                    price=player.price,
                )
            ),
            points_per_million=(
                self._calculate_points_per_million(
                    points=player.points,
                    price=player.price,
                )
            ),
            trend=self._calculate_trend(
                price_change=None,
                price_increment=player.price_increment,
            ),
            data_phase=data_phase,
            data_confidence=data_confidence,
            status=player.status,
            status_info=player.status_info,
            snapshots_count=0,
        )

    @staticmethod
    def _has_current_performance(
        *,
        current_points: int,
        current_average_points: float,
        matches_played: int,
    ) -> bool:
        return (
            matches_played > 0
            or current_points > 0
            or current_average_points > 0
        )

    @classmethod
    def _calculate_effective_points(
        cls,
        *,
        current_points: int,
        previous_season_points: int,
        matches_played: int,
        has_current_performance: bool,
    ) -> float:
        if (
            matches_played <= 0
            and has_current_performance
        ):
            return float(current_points)

        if matches_played <= 0:
            return float(previous_season_points)

        if matches_played <= 5:
            return round(
                (
                    previous_season_points * 0.60
                    + current_points * 0.40
                ),
                2,
            )

        if matches_played <= 10:
            return round(
                (
                    previous_season_points * 0.30
                    + current_points * 0.70
                ),
                2,
            )

        return float(current_points)

    @classmethod
    def _calculate_effective_average_points(
        cls,
        *,
        current_average_points: float,
        previous_season_points: int,
        matches_played: int,
        has_current_performance: bool,
    ) -> float:
        if (
            matches_played <= 0
            and has_current_performance
        ):
            return round(
                current_average_points,
                2,
            )

        previous_average = (
            cls._calculate_previous_season_average(
                previous_season_points
            )
        )

        if matches_played <= 0:
            return previous_average

        if matches_played <= 5:
            return round(
                (
                    previous_average * 0.60
                    + current_average_points * 0.40
                ),
                2,
            )

        if matches_played <= 10:
            return round(
                (
                    previous_average * 0.30
                    + current_average_points * 0.70
                ),
                2,
            )

        return round(
            current_average_points,
            2,
        )

    @classmethod
    def _calculate_previous_season_average(
        cls,
        previous_season_points: int,
    ) -> float:
        if previous_season_points <= 0:
            return 0.0

        return round(
            previous_season_points
            / cls.REGULAR_SEASON_MATCHES,
            2,
        )

    @staticmethod
    def _calculate_data_phase(
        *,
        matches_played: int,
        snapshots_count: int,
        has_current_performance: bool,
    ) -> tuple[str, float]:
        if (
            matches_played <= 0
            and has_current_performance
        ):
            base_confidence = 0.85
            phase = "current_season"

        elif matches_played <= 0:
            base_confidence = 0.45
            phase = "preseason"

        elif matches_played <= 5:
            base_confidence = 0.60
            phase = "early_season"

        elif matches_played <= 10:
            base_confidence = 0.80
            phase = "transition"

        else:
            base_confidence = 0.95
            phase = "current_season"

        history_bonus = min(
            snapshots_count / 20,
            1.0,
        ) * 0.05

        confidence = min(
            base_confidence + history_bonus,
            1.0,
        )

        return (
            phase,
            round(
                confidence,
                2,
            ),
        )

    @staticmethod
    def _calculate_change(
        current_value: int,
        previous_value: int | None,
    ) -> int | None:
        if previous_value is None:
            return None

        return current_value - previous_value

    @staticmethod
    def _calculate_percentage_change(
        current_value: int,
        previous_value: int | None,
    ) -> float | None:
        if previous_value is None:
            return None

        if previous_value <= 0:
            return None

        change = current_value - previous_value

        return round(
            change / previous_value * 100,
            2,
        )

    @staticmethod
    def _calculate_points_per_million(
        points: int | float,
        price: int,
    ) -> float:
        if price <= 0:
            return 0.0

        return round(
            points / (price / 1_000_000),
            2,
        )

    @staticmethod
    def _calculate_trend(
        *,
        price_change: int | None,
        price_increment: int,
    ) -> str:
        if price_increment > 0:
            return "rising"

        if price_increment < 0:
            return "falling"

        if price_change is None:
            return "unknown"

        if price_change > 0:
            return "rising"

        if price_change < 0:
            return "falling"

        return "stable"