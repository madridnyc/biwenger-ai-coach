from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config.settings import settings
from app.database.database import get_db
from app.providers.biwenger import (
    BiwengerAuthenticationError,
    BiwengerClient,
    BiwengerConnectionError,
    BiwengerRequestError,
)
from app.providers.mock import MockBiwengerProvider
from app.schemas.real_biwenger_sync import RealBiwengerSyncResponse
from app.schemas.sync import SyncResponse
from app.services.biwenger import RealBiwengerDataService, RealBiwengerSyncService
from app.services.sync_service import SyncService

router = APIRouter(
    prefix="/sync",
    tags=["Sync"],
)


@router.post(
    "/mock",
    response_model=SyncResponse,
)
def synchronize_mock_data(
    db: Session = Depends(get_db),
):
    provider = MockBiwengerProvider()
    service = SyncService(provider)

    return service.synchronize(db)


@router.post(
    "/real",
    response_model=RealBiwengerSyncResponse,
)
def synchronize_real_data(
    db: Session = Depends(get_db),
):
    """Download and persist the configured user's real Biwenger league data."""
    if not settings.BIWENGER_EMAIL or not settings.BIWENGER_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Faltan BIWENGER_EMAIL o BIWENGER_PASSWORD "
                "en backend/.env."
            ),
        )

    try:
        with BiwengerClient(
            email=settings.BIWENGER_EMAIL,
            password=settings.BIWENGER_PASSWORD,
        ) as client:
            client.login()
            account_response = client.get_account()
            context = _resolve_biwenger_context(account_response)

            real_data = RealBiwengerDataService(client).get_real_data(
                user_id=context["user_id"],
                league_id=context["league_id"],
                competition=context["competition"],
                score_id=context["score_id"],
            )

        return RealBiwengerSyncService().synchronize(
            db,
            real_data=real_data,
            email=settings.BIWENGER_EMAIL,
        )
    except BiwengerAuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except (BiwengerConnectionError, BiwengerRequestError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


def _resolve_biwenger_context(
    account_response: Mapping[str, Any],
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

    selected_league: Mapping[str, Any] | None = None

    if settings.BIWENGER_LEAGUE_ID is not None:
        selected_league = next(
            (
                league
                for league in leagues
                if league["league_id"] == settings.BIWENGER_LEAGUE_ID
            ),
            None,
        )

        if selected_league is None:
            raise ValueError(
                "BIWENGER_LEAGUE_ID no pertenece a la cuenta autenticada."
            )
    else:
        selected_league = leagues[0]

    league_id = selected_league["league_id"]
    account_user_id = selected_league["user_id"] or (
        _find_user_id(data, account_data)
    )
    user_id = settings.BIWENGER_USER_ID or account_user_id

    if league_id is None or user_id is None:
        raise ValueError(
            "No se pudieron determinar la liga y el usuario de Biwenger."
        )

    competition = selected_league["competition"]
    score_id = selected_league["score_id"]

    return {
        "league_id": league_id,
        "user_id": user_id,
        "competition": (
            competition or settings.BIWENGER_COMPETITION
        ),
        "score_id": score_id or settings.BIWENGER_SCORE_ID,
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
        "competition": _competition_slug(
            league.get("competition"),
        ),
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
    if isinstance(value, bool):
        return None

    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None

    return parsed if parsed > 0 else None
