from collections.abc import Mapping, Sequence
from typing import Any


def resolve_biwenger_context(
    account_response: Mapping[str, Any],
    *,
    preferred_league_id: int | None = None,
    preferred_user_id: int | None = None,
    default_competition: str = "la-liga",
    default_score_id: int = 5,
) -> dict[str, Any]:
    data = account_response.get("data")
    if not isinstance(data, Mapping):
        raise ValueError("Biwenger no devolvió los datos de la cuenta.")

    account = data.get("account")
    account_data = account if isinstance(account, Mapping) else None
    raw_leagues = _find_league_list(data, account_data)
    leagues = [
        normalized
        for entry in raw_leagues
        if isinstance(entry, Mapping)
        if (normalized := _normalize_league_entry(entry)) is not None
    ]

    if not leagues:
        raise ValueError("La cuenta de Biwenger no contiene ninguna liga.")

    if preferred_league_id is not None:
        selected_league = next(
            (
                league
                for league in leagues
                if league["league_id"] == preferred_league_id
            ),
            None,
        )
        if selected_league is None:
            raise ValueError(
                "La liga seleccionada no pertenece a la cuenta autenticada."
            )
    else:
        selected_league = leagues[0]

    account_user_id = selected_league["user_id"] or _find_user_id(
        data,
        account_data,
    )
    user_id = preferred_user_id or account_user_id
    league_id = selected_league["league_id"]

    if league_id is None or user_id is None:
        raise ValueError(
            "No se pudieron determinar la liga y el usuario de Biwenger."
        )

    return {
        "league_id": league_id,
        "user_id": user_id,
        "competition": (
            selected_league["competition"] or default_competition
        ),
        "score_id": selected_league["score_id"] or default_score_id,
        "available_leagues": leagues,
    }


def _find_league_list(
    data: Mapping[str, Any],
    account_data: Mapping[str, Any] | None,
) -> Sequence[Any]:
    for container in (data, account_data):
        if container is None:
            continue
        raw_leagues = container.get("leagues")
        if isinstance(raw_leagues, Sequence) and not isinstance(
            raw_leagues,
            (str, bytes),
        ):
            return raw_leagues
    raise ValueError("La cuenta de Biwenger no contiene ninguna liga.")


def _normalize_league_entry(
    entry: Mapping[str, Any],
) -> dict[str, Any] | None:
    nested_league = entry.get("league")
    is_user_profile = isinstance(nested_league, Mapping)
    league = nested_league if is_user_profile else entry
    league_id = _safe_int(league.get("id"))
    if league_id is None:
        return None

    user_id = _find_user_id(entry, league)
    if user_id is None and is_user_profile:
        user_id = _safe_int(entry.get("id"))

    return {
        "league_id": league_id,
        "user_id": user_id,
        "competition": _competition_slug(league.get("competition")),
        "score_id": _first_safe_int(
            league,
            "scoreID",
            "scoreId",
            "score_id",
        ),
    }


def _find_user_id(
    *containers: Mapping[str, Any] | None,
) -> int | None:
    for container in containers:
        if container is None:
            continue
        direct_id = _first_safe_int(
            container,
            "userID",
            "userId",
            "user_id",
        )
        if direct_id is not None:
            return direct_id
        for key in ("user", "manager"):
            nested_user = container.get(key)
            if isinstance(nested_user, Mapping):
                nested_id = _safe_int(nested_user.get("id"))
                if nested_id is not None:
                    return nested_id
    return None


def _competition_slug(value: Any) -> str | None:
    if isinstance(value, Mapping):
        value = value.get("slug")
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    return normalized or None


def _first_safe_int(
    container: Mapping[str, Any],
    *keys: str,
) -> int | None:
    for key in keys:
        parsed = _safe_int(container.get(key))
        if parsed is not None:
            return parsed
    return None


def _safe_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None
