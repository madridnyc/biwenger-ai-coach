from app.core.constants import RecommendationAction


class ActionClassifier:
    BUY_THRESHOLD = 70
    SELL_THRESHOLD = 40

    STRONG_BUY_THRESHOLD = 85
    POSITIVE_HOLD_THRESHOLD = 55
    STRONG_SELL_THRESHOLD = 25

    @classmethod
    def classify(
        cls,
        score: int,
    ) -> str:
        """
        Devuelve la acción principal compatible con el resto
        de la aplicación: buy, hold o sell.
        """
        normalized_score = cls._normalize_score(
            score
        )

        if normalized_score >= cls.BUY_THRESHOLD:
            return RecommendationAction.BUY

        if normalized_score < cls.SELL_THRESHOLD:
            return RecommendationAction.SELL

        return RecommendationAction.HOLD

    @classmethod
    def classify_level(
        cls,
        score: int,
    ) -> str:
        """
        Devuelve un nivel de recomendación más detallado sin
        sustituir la clasificación principal buy/hold/sell.
        """
        normalized_score = cls._normalize_score(
            score
        )

        if (
            normalized_score
            >= cls.STRONG_BUY_THRESHOLD
        ):
            return "strong_buy"

        if normalized_score >= cls.BUY_THRESHOLD:
            return "buy"

        if (
            normalized_score
            >= cls.POSITIVE_HOLD_THRESHOLD
        ):
            return "hold_positive"

        if normalized_score >= cls.SELL_THRESHOLD:
            return "hold_cautious"

        if (
            normalized_score
            >= cls.STRONG_SELL_THRESHOLD
        ):
            return "sell"

        return "strong_sell"

    @classmethod
    def describe_level(
        cls,
        score: int,
    ) -> str:
        level = cls.classify_level(
            score
        )

        descriptions = {
            "strong_buy": (
                "Compra prioritaria: valoración muy alta."
            ),
            "buy": (
                "Compra recomendada."
            ),
            "hold_positive": (
                "Mantener: perspectivas positivas."
            ),
            "hold_cautious": (
                "Mantener con precaución."
            ),
            "sell": (
                "Venta recomendada."
            ),
            "strong_sell": (
                "Venta prioritaria: riesgo o rendimiento "
                "insuficiente."
            ),
        }

        return descriptions[level]

    @staticmethod
    def _normalize_score(
        score: int,
    ) -> int:
        return max(
            0,
            min(
                int(score),
                100,
            ),
        )