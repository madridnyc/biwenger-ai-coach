from __future__ import annotations

from dataclasses import dataclass

from app.schemas.player_analytics import PlayerAnalyticsResponse


@dataclass(frozen=True)
class ScoreComponent:
    name: str
    score: int
    maximum: int
    reason: str


def calculate_form_score(
    analytics: PlayerAnalyticsResponse,
    maximum: int,
) -> ScoreComponent:
    average = analytics.effective_average_points

    if average >= 8:
        ratio = 1.0
        reason = (
            "Forma excelente: media efectiva de al menos "
            "8 puntos."
        )

    elif average >= 7:
        ratio = 0.9
        reason = (
            "Forma muy alta: media efectiva de al menos "
            "7 puntos."
        )

    elif average >= 6:
        ratio = 0.78
        reason = (
            "Buena forma: media efectiva de al menos "
            "6 puntos."
        )

    elif average >= 5:
        ratio = 0.65
        reason = (
            "Forma positiva: media efectiva de al menos "
            "5 puntos."
        )

    elif average >= 4:
        ratio = 0.52
        reason = (
            "Forma aceptable: media efectiva de al menos "
            "4 puntos."
        )

    elif average >= 3:
        ratio = 0.4
        reason = "Forma discreta."

    elif average > 0:
        ratio = 0.25
        reason = (
            "Forma baja según los datos efectivos "
            "disponibles."
        )

    else:
        ratio = 0.12
        reason = (
            "No hay rendimiento suficiente para valorar "
            "positivamente la forma."
        )

    status_multiplier, status_reason = (
        _calculate_status_multiplier(
            status=analytics.status,
        )
    )

    adjusted_ratio = ratio * status_multiplier

    if analytics.data_phase == "preseason":
        reason = (
            f"{reason} Evaluación provisional basada "
            "principalmente en la temporada anterior."
        )

    elif analytics.data_phase == "early_season":
        reason = (
            f"{reason} Evaluación combinada entre la "
            "temporada anterior y la actual."
        )

    if status_reason:
        reason = f"{reason} {status_reason}"

    return ScoreComponent(
        name="form",
        score=_calculate_component_score(
            maximum=maximum,
            ratio=adjusted_ratio,
        ),
        maximum=maximum,
        reason=reason,
    )


def calculate_profitability_score(
    analytics: PlayerAnalyticsResponse,
    maximum: int,
) -> ScoreComponent:
    profitability = (
        analytics.effective_points_per_million
    )

    if profitability >= 60:
        ratio = 1.0
        reason = (
            "Rentabilidad efectiva excepcional por millón."
        )

    elif profitability >= 40:
        ratio = 0.9
        reason = (
            "Rentabilidad efectiva muy alta por millón."
        )

    elif profitability >= 25:
        ratio = 0.78
        reason = (
            "Rentabilidad efectiva alta por millón."
        )

    elif profitability >= 15:
        ratio = 0.65
        reason = (
            "Buena rentabilidad efectiva por millón."
        )

    elif profitability >= 8:
        ratio = 0.5
        reason = (
            "Rentabilidad efectiva moderada por millón."
        )

    elif profitability > 0:
        ratio = 0.3
        reason = (
            "Rentabilidad efectiva baja por millón."
        )

    else:
        ratio = 0.12
        reason = (
            "No hay puntos efectivos suficientes para "
            "valorar la rentabilidad."
        )

    if analytics.current_price <= 250_000:
        ratio = min(
            ratio + 0.08,
            1.0,
        )

        reason = (
            f"{reason} Su precio reducido limita el "
            "riesgo financiero."
        )

    elif analytics.current_price >= 10_000_000:
        ratio = max(
            ratio - 0.08,
            0.0,
        )

        reason = (
            f"{reason} Su precio elevado exige un "
            "rendimiento superior."
        )

    return ScoreComponent(
        name="profitability",
        score=_calculate_component_score(
            maximum=maximum,
            ratio=ratio,
        ),
        maximum=maximum,
        reason=reason,
    )


def calculate_trend_score(
    analytics: PlayerAnalyticsResponse,
    maximum: int,
) -> ScoreComponent:
    total_change = (
        analytics.price_change_total_percentage
    )
    price_increment = analytics.price_increment

    if price_increment > 100_000:
        ratio = 1.0
        reason = (
            "Tendencia de mercado muy positiva: subida "
            "diaria superior a 100.000."
        )

    elif price_increment > 25_000:
        ratio = 0.88
        reason = (
            "Tendencia de mercado positiva: el jugador "
            "está aumentando claramente de valor."
        )

    elif price_increment > 0:
        ratio = 0.72
        reason = (
            "Tendencia de mercado ligeramente positiva."
        )

    elif price_increment < -100_000:
        ratio = 0.08
        reason = (
            "Tendencia de mercado muy negativa: caída "
            "diaria superior a 100.000."
        )

    elif price_increment < -25_000:
        ratio = 0.2
        reason = (
            "Tendencia de mercado negativa: el valor "
            "está cayendo claramente."
        )

    elif price_increment < 0:
        ratio = 0.35
        reason = (
            "Tendencia de mercado ligeramente negativa."
        )

    elif total_change is None:
        ratio = 0.45
        reason = (
            "No hay histórico suficiente para valorar "
            "la tendencia de precio."
        )

    elif total_change >= 20:
        ratio = 1.0
        reason = (
            "Tendencia histórica de precio muy positiva."
        )

    elif total_change >= 5:
        ratio = 0.8
        reason = (
            "Tendencia histórica de precio positiva."
        )

    elif total_change > -5:
        ratio = 0.55
        reason = (
            "Tendencia histórica de precio estable."
        )

    elif total_change > -20:
        ratio = 0.3
        reason = (
            "Tendencia histórica de precio negativa."
        )

    else:
        ratio = 0.1
        reason = (
            "Tendencia histórica de precio muy negativa."
        )

    return ScoreComponent(
        name="trend",
        score=_calculate_component_score(
            maximum=maximum,
            ratio=ratio,
        ),
        maximum=maximum,
        reason=reason,
    )


def calculate_market_value_score(
    analytics: PlayerAnalyticsResponse,
    maximum: int,
) -> ScoreComponent:
    highest_price = analytics.highest_price
    lowest_price = analytics.lowest_price
    current_price = analytics.current_price

    if current_price <= 0:
        ratio = 0.0
        reason = (
            "No existe un precio de mercado válido."
        )

    elif highest_price <= 0:
        ratio = 0.45
        reason = (
            "No hay datos suficientes sobre el máximo "
            "histórico."
        )

    elif highest_price == lowest_price:
        ratio = 0.5
        reason = (
            "El precio permanece estable durante el "
            "histórico disponible."
        )

    else:
        historical_range = highest_price - lowest_price

        position_in_range = (
            current_price - lowest_price
        ) / historical_range

        position_in_range = max(
            0.0,
            min(
                position_in_range,
                1.0,
            ),
        )

        if position_in_range <= 0.20:
            ratio = 0.75
            reason = (
                "Precio situado cerca del mínimo del "
                "histórico disponible."
            )

        elif position_in_range <= 0.45:
            ratio = 0.68
            reason = (
                "Precio situado en la zona baja de su "
                "histórico."
            )

        elif position_in_range <= 0.70:
            ratio = 0.58
            reason = (
                "Precio situado en una zona intermedia "
                "de su histórico."
            )

        elif position_in_range <= 0.90:
            ratio = 0.48
            reason = (
                "Precio situado en la zona alta de su "
                "histórico."
            )

        else:
            ratio = 0.38
            reason = (
                "Precio muy próximo al máximo del "
                "histórico disponible."
            )

    if analytics.trend == "rising":
        ratio = min(
            ratio + 0.12,
            1.0,
        )

        reason = (
            f"{reason} La tendencia actual es ascendente."
        )

    elif analytics.trend == "falling":
        ratio = max(
            ratio - 0.15,
            0.0,
        )

        reason = (
            f"{reason} La tendencia actual es descendente."
        )

    return ScoreComponent(
        name="market_value",
        score=_calculate_component_score(
            maximum=maximum,
            ratio=ratio,
        ),
        maximum=maximum,
        reason=reason,
    )


def calculate_history_score(
    analytics: PlayerAnalyticsResponse,
    maximum: int,
) -> ScoreComponent:
    count = analytics.snapshots_count
    confidence = analytics.data_confidence

    if count >= 20:
        history_ratio = 1.0
        reason = (
            "Histórico amplio y muy fiable."
        )

    elif count >= 10:
        history_ratio = 0.9
        reason = (
            "Histórico amplio para el análisis."
        )

    elif count >= 5:
        history_ratio = 0.72
        reason = (
            "Histórico suficiente para el análisis."
        )

    elif count >= 2:
        history_ratio = 0.5
        reason = (
            "Histórico todavía limitado."
        )

    elif count == 1:
        history_ratio = 0.25
        reason = (
            "Solo existe una instantánea histórica."
        )

    else:
        history_ratio = 0.0
        reason = (
            "No existe histórico del jugador."
        )

    combined_ratio = (
        history_ratio * 0.65
        + confidence * 0.35
    )

    reason = (
        f"{reason} Confianza general de los datos: "
        f"{round(confidence * 100)} %."
    )

    return ScoreComponent(
        name="history",
        score=_calculate_component_score(
            maximum=maximum,
            ratio=combined_ratio,
        ),
        maximum=maximum,
        reason=reason,
    )


def _calculate_status_multiplier(
    *,
    status: str,
) -> tuple[float, str]:
    normalized_status = status.strip().lower()

    if normalized_status in {
        "",
        "ok",
        "fit",
        "available",
        "active",
    }:
        return 1.0, ""

    if normalized_status in {
        "doubt",
        "doubtful",
        "questionable",
    }:
        return (
            0.7,
            "Su estado de duda reduce la valoración.",
        )

    if normalized_status in {
        "injured",
        "lesionado",
        "out",
        "unavailable",
    }:
        return (
            0.35,
            "La lesión reduce considerablemente la valoración.",
        )

    if normalized_status in {
        "suspended",
        "sanctioned",
        "sancionado",
    }:
        return (
            0.45,
            "La sanción reduce temporalmente la valoración.",
        )

    return (
        0.85,
        "Su estado actual introduce un riesgo adicional.",
    )


def _calculate_component_score(
    *,
    maximum: int,
    ratio: float,
) -> int:
    normalized_ratio = max(
        0.0,
        min(
            ratio,
            1.0,
        ),
    )

    return round(
        maximum * normalized_ratio
    )