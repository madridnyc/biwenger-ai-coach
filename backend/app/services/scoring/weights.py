from dataclasses import dataclass

from app.core.exceptions import InvalidScoreWeightsError


@dataclass(frozen=True)
class ScoreWeights:
    form: int = 25
    profitability: int = 25
    trend: int = 20
    market_value: int = 15
    history: int = 15

    def validate(self) -> None:
        total = (
            self.form
            + self.profitability
            + self.trend
            + self.market_value
            + self.history
        )

        if total != 100:
            raise InvalidScoreWeightsError(
                "La suma de los pesos del score debe ser 100."
            )


DEFAULT_SCORE_WEIGHTS = ScoreWeights()
DEFAULT_SCORE_WEIGHTS.validate()