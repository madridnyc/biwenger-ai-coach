from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.schemas.ai_coach import AICoachIntent


@dataclass(frozen=True)
class DetectedIntent:
    intent: AICoachIntent
    confidence: float


class AICoachIntentDetector:
    INTENT_KEYWORDS: dict[
        AICoachIntent,
        tuple[str, ...],
    ] = {
        "daily_plan": (
            "que hago hoy",
            "plan de hoy",
            "plan diario",
            "recomendacion del dia",
            "acciones de hoy",
            "que deberia hacer",
        ),
        "lineup": (
            "once",
            "alineacion",
            "formacion",
            "titulares",
            "quienes juegan",
            "equipo titular",
        ),
        "captain": (
            "capitan",
            "mejor capitan",
            "a quien pongo de capitan",
        ),
        "goalscorer": (
            "goleador",
            "marcara",
            "probabilidad de gol",
            "quien va a marcar",
            "delantero recomendado",
        ),
        "transfers": (
            "fichaje",
            "fichajes",
            "comprar",
            "mercado",
            "mejor compra",
            "a quien ficho",
            "a quien comprar",
        ),
        "sell": (
            "vender",
            "vendo",
            "venta",
            "a quien vendo",
            "jugador saliente",
        ),
        "balance": (
            "saldo",
            "dinero",
            "presupuesto",
            "cuanto tengo",
        ),
        "risks": (
            "riesgo",
            "riesgos",
            "lesionado",
            "lesionados",
            "dudoso",
            "dudosos",
            "advertencias",
            "problemas",
        ),
        "help": (
            "ayuda",
            "que puedes hacer",
            "como funciona",
            "preguntas disponibles",
        ),
    }

    def detect(
        self,
        message: str,
    ) -> DetectedIntent:
        normalized_message = (
            self._normalize_text(message)
        )

        if not normalized_message:
            return DetectedIntent(
                intent="unknown",
                confidence=0.0,
            )

        scores: dict[
            AICoachIntent,
            int,
        ] = {}

        for intent, keywords in (
            self.INTENT_KEYWORDS.items()
        ):
            score = sum(
                self._keyword_matches(
                    normalized_message,
                    keyword,
                )
                for keyword in keywords
            )

            if score > 0:
                scores[intent] = score

        if not scores:
            return DetectedIntent(
                intent="unknown",
                confidence=0.30,
            )

        selected_intent = max(
            scores,
            key=scores.get,
        )

        selected_score = scores[
            selected_intent
        ]

        confidence = min(
            0.98,
            0.60
            + selected_score * 0.12,
        )

        return DetectedIntent(
            intent=selected_intent,
            confidence=round(
                confidence,
                2,
            ),
        )

    @staticmethod
    def _keyword_matches(
        message: str,
        keyword: str,
    ) -> int:
        normalized_keyword = (
            AICoachIntentDetector
            ._normalize_text(keyword)
        )

        if normalized_keyword in message:
            return 2

        keyword_words = set(
            normalized_keyword.split()
        )

        message_words = set(
            message.split()
        )

        common_words = (
            keyword_words
            & message_words
        )

        if (
            keyword_words
            and len(common_words)
            / len(keyword_words)
            >= 0.60
        ):
            return 1

        return 0

    @staticmethod
    def _normalize_text(
        value: str,
    ) -> str:
        normalized = unicodedata.normalize(
            "NFKD",
            value,
        )

        normalized = "".join(
            character
            for character in normalized
            if not unicodedata.combining(
                character
            )
        )

        normalized = normalized.lower()

        normalized = re.sub(
            r"[^a-z0-9\s]",
            " ",
            normalized,
        )

        return " ".join(
            normalized.split()
        )