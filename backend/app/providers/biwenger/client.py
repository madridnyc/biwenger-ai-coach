from __future__ import annotations

from time import time_ns
from typing import Any

import httpx

from app.config.settings import settings


class BiwengerAuthenticationError(Exception):
    """Error al iniciar sesión o autenticar la petición."""


class BiwengerConnectionError(Exception):
    """Error de conexión o respuesta de Biwenger."""


class BiwengerRequestError(Exception):
    """Error general al comunicarse con Biwenger."""


class BiwengerClient:
    BASE_URL = "https://biwenger.as.com/api/v2"

    DEFAULT_USER_FIELDS = (
        "*,"
        "account(id,name),"
        "league(id,name,competition,mode,scoreID),"
        "players(id,owner),"
        "market,"
        "seasons,"
        "offers,"
        "lastPositions"
    )

    DEFAULT_MANAGER_FIELDS = (
        "*,"
        "account(id,name),"
        "players(id,owner),"
        "lineups(round,points,count,position),"
        "league(id,name,competition,mode,scoreID),"
        "market,"
        "seasons,"
        "lastPositions"
    )

    DEFAULT_LEAGUE_FIELDS = (
        "*,"
        "standings"
    )

    CURRENT_LINEUP_FIELDS = (
        "*,"
        "lineup("
        "type,"
        "playersID,"
        "reservesID,"
        "captain,"
        "striker,"
        "coach,"
        "date"
        "),"
        "players(id,owner)"
    )
    SAVE_LINEUP_FIELDS = "*,lineup(date)"

    def __init__(
        self,
        email: str,
        password: str,
        timeout: float = 20.0,
    ) -> None:
        self.email = email.strip()
        self.password = password
        self.token: str | None = None

        self.client = httpx.Client(
            base_url=self.BASE_URL,
            timeout=timeout,
            follow_redirects=True,
            headers={
                "Accept": "application/json",
                "Accept-Language": (
                    "es-ES,es;q=0.9,"
                    "en-US;q=0.8,en;q=0.7"
                ),
                "Content-Type": (
                    "application/json; charset=utf-8"
                ),
                "Origin": "https://biwenger.as.com",
                "Referer": "https://biwenger.as.com/login",
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(Windows NT 10.0; Win64; x64; rv:153.0) "
                    "Gecko/20100101 Firefox/153.0"
                ),
                "X-Lang": "es",
                "X-Version": "631",
            },
        )

    def __enter__(self) -> BiwengerClient:
        return self

    def __exit__(
        self,
        exc_type: object,
        exc_value: object,
        traceback: object,
    ) -> None:
        self.close()

    def close(self) -> None:
        self.client.close()

    def login(self) -> None:
        """Inicia sesión y configura el token Bearer."""
        try:
            response = self.client.post(
                "/auth/login",
                json={
                    "email": self.email,
                    "password": self.password,
                },
            )

            if response.status_code in {401, 403}:
                detail = self._extract_error_detail(response)
                raise BiwengerAuthenticationError(
                    f"HTTP {response.status_code}: {detail}"
                )

            response.raise_for_status()
            data = self._read_json(response)

            token = data.get("token")

            if not token:
                nested_data = data.get("data")
                token = (
                    data.get("access_token")
                    or (
                        nested_data.get("token")
                        if isinstance(nested_data, dict)
                        else None
                    )
                )

            if not token:
                raise BiwengerAuthenticationError(
                    "Biwenger no devolvió ningún token."
                )

            self.token = str(token)
            self.client.headers.update(
                {
                    "Authorization": f"Bearer {self.token}",
                }
            )

        except BiwengerAuthenticationError:
            raise
        except httpx.TimeoutException as exc:
            raise BiwengerConnectionError(
                "Tiempo de espera agotado al iniciar sesión."
            ) from exc
        except httpx.HTTPStatusError as exc:
            detail = self._extract_error_detail(exc.response)
            raise BiwengerConnectionError(
                f"Error HTTP {exc.response.status_code}: {detail}"
            ) from exc
        except httpx.RequestError as exc:
            raise BiwengerConnectionError(
                f"No se pudo conectar con Biwenger: {exc}"
            ) from exc

    def get_account(self) -> dict[str, Any]:
        return self._execute_get(
            path="/account",
            operation_name="consultar la cuenta",
        )

    def get_home_data(
        self,
        *,
        user_id: int,
        league_id: int,
    ) -> dict[str, Any]:
        headers = self._build_league_headers(
            user_id=user_id,
            league_id=league_id,
        )

        return self._execute_get(
            path="/home",
            operation_name=(
                "consultar la actividad reciente de la liga"
            ),
            headers=headers,
        )

    def get_user_data(
        self,
        *,
        user_id: int,
        league_id: int,
        fields: str | None = None,
        context_user_id: int | None = None,
    ) -> dict[str, Any]:
        request_fields = (
            fields
            if fields is not None
            else self.DEFAULT_USER_FIELDS
        )

        header_user_id = (
            context_user_id
            if context_user_id is not None
            else user_id
        )

        headers = self._build_league_headers(
            user_id=header_user_id,
            league_id=league_id,
        )

        return self._execute_get(
            path=f"/user/{user_id}",
            operation_name="consultar los datos del usuario",
            params={
                "fields": request_fields,
            },
            headers=headers,
        )

    def get_manager_data(
        self,
        *,
        manager_id: int,
        current_user_id: int,
        league_id: int,
        fields: str | None = None,
    ) -> dict[str, Any]:
        if manager_id <= 0:
            raise ValueError(
                "manager_id debe ser un entero positivo."
            )

        return self.get_user_data(
            user_id=manager_id,
            league_id=league_id,
            fields=(
                fields
                if fields is not None
                else self.DEFAULT_MANAGER_FIELDS
            ),
            context_user_id=current_user_id,
        )

    def get_league_data(
        self,
        *,
        user_id: int,
        league_id: int,
        fields: str | None = None,
    ) -> dict[str, Any]:
        request_fields = (
            fields
            if fields is not None
            else self.DEFAULT_LEAGUE_FIELDS
        )

        headers = self._build_league_headers(
            user_id=user_id,
            league_id=league_id,
        )

        return self._execute_get(
            path="/league",
            operation_name="consultar la clasificación de la liga",
            params={
                "fields": request_fields,
            },
            headers=headers,
        )

    def get_market(
        self,
        *,
        user_id: int,
        league_id: int,
    ) -> dict[str, Any]:
        headers = self._build_league_headers(
            user_id=user_id,
            league_id=league_id,
        )

        return self._execute_get(
            path="/market",
            operation_name="consultar el mercado",
            headers=headers,
        )

    def get_current_lineup(
        self,
        *,
        user_id: int,
        league_id: int,
        force_refresh: bool = True,
    ) -> dict[str, Any]:
        """
        Consulta la alineación actualmente guardada en Biwenger.

        La web de Biwenger realiza esta lectura contra ``/user``
        y solicita expresamente ``playersID`` y ``reservesID``.
        Consultar ``/user/{user_id}`` con ``lineup(*)`` devuelve
        únicamente metadatos y omite esos dos campos.

        Cuando ``force_refresh`` es verdadero se añaden cabeceras
        anti-caché y un parámetro único. Esto evita verificar un
        guardado nuevo contra una respuesta antigua almacenada por
        la infraestructura de Biwenger.
        """
        headers = self._build_league_headers(
            user_id=user_id,
            league_id=league_id,
        )

        params: dict[str, Any] = {
            "fields": self.CURRENT_LINEUP_FIELDS,
        }

        if force_refresh:
            headers.update(
                {
                    "Cache-Control": (
                        "no-cache, no-store, max-age=0"
                    ),
                    "Pragma": "no-cache",
                }
            )
            params["_ts"] = time_ns()

        return self._execute_get(
            path="/user",
            operation_name="consultar la alineación actual",
            params=params,
            headers=headers,
        )

    def save_lineup(
        self,
        *,
        user_id: int,
        league_id: int,
        formation: str,
        player_ids: list[int],
        reserve_ids: list[int | None],
        captain_id: int | None,
        striker_id: int | None,
    ) -> dict[str, Any]:
        """
        Guarda una alineación en Biwenger mediante PUT /user.

        Los IDs recibidos por este método deben ser IDs externos
        de Biwenger, no IDs internos de la base de datos.
        """
        headers = self._build_league_headers(
            user_id=user_id,
            league_id=league_id,
        )

        payload = {
            "lineup": {
                "captain": captain_id,
                "playersID": player_ids,
                "reservesID": reserve_ids,
                "striker": striker_id,
                "type": formation,
            }
        }

        return self._execute_put(
            path="/user",
            operation_name="guardar la alineación",
            params={
                "fields": self.SAVE_LINEUP_FIELDS,
            },
            headers=headers,
            json=payload,
        )

    def get_competition_data(
        self,
        *,
        competition: str,
        language: str = "es",
        score_id: int = 5,
    ) -> dict[str, Any]:
        competition_slug = competition.strip()

        if not competition_slug:
            raise ValueError(
                "La competición no puede estar vacía."
            )

        if score_id <= 0:
            raise ValueError(
                "score_id debe ser un entero positivo."
            )

        url = (
            "https://cf.biwenger.com/api/v2/"
            f"competitions/{competition_slug}/data"
        )

        return self._execute_get(
            path=url,
            operation_name="consultar los datos de la competición",
            params={
                "lang": language,
                "score": score_id,
            },
            require_authentication=False,
        )

    def _execute_get(
        self,
        *,
        path: str,
        operation_name: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        require_authentication: bool = True,
    ) -> dict[str, Any]:
        if require_authentication:
            self._require_authentication()

        try:
            response = self.client.get(
                path,
                params=params,
                headers=headers,
            )
            return self._handle_response(
                response=response,
                operation_name=operation_name,
            )
        except BiwengerAuthenticationError:
            raise
        except httpx.TimeoutException as exc:
            raise BiwengerConnectionError(
                f"Tiempo de espera agotado al {operation_name}."
            ) from exc
        except httpx.HTTPStatusError as exc:
            detail = self._extract_error_detail(exc.response)
            raise BiwengerConnectionError(
                f"Error HTTP {exc.response.status_code} "
                f"al {operation_name}: {detail}"
            ) from exc
        except httpx.RequestError as exc:
            raise BiwengerConnectionError(
                f"No se pudo {operation_name}: {exc}"
            ) from exc

    def _execute_put(
        self,
        *,
        path: str,
        operation_name: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self._require_authentication()

        try:
            response = self.client.put(
                path,
                params=params,
                headers=headers,
                json=json,
            )
            return self._handle_response(
                response=response,
                operation_name=operation_name,
            )
        except BiwengerAuthenticationError:
            raise
        except httpx.TimeoutException as exc:
            raise BiwengerConnectionError(
                f"Tiempo de espera agotado al {operation_name}."
            ) from exc
        except httpx.HTTPStatusError as exc:
            detail = self._extract_error_detail(exc.response)
            raise BiwengerConnectionError(
                f"Error HTTP {exc.response.status_code} "
                f"al {operation_name}: {detail}"
            ) from exc
        except httpx.RequestError as exc:
            raise BiwengerConnectionError(
                f"No se pudo {operation_name}: {exc}"
            ) from exc

    def _handle_response(
        self,
        *,
        response: httpx.Response,
        operation_name: str,
    ) -> dict[str, Any]:
        if response.status_code in {401, 403}:
            detail = self._extract_error_detail(response)
            raise BiwengerAuthenticationError(
                f"HTTP {response.status_code}: {detail}"
            )

        response.raise_for_status()
        return self._read_json(response)

    @staticmethod
    def _build_league_headers(
        *,
        user_id: int,
        league_id: int,
    ) -> dict[str, str]:
        if user_id <= 0:
            raise ValueError(
                "user_id debe ser un entero positivo."
            )

        if league_id <= 0:
            raise ValueError(
                "league_id debe ser un entero positivo."
            )

        return {
            "X-User": str(user_id),
            "X-League": str(league_id),
        }

    def _require_authentication(self) -> None:
        if not self.token:
            raise BiwengerAuthenticationError(
                "Debe iniciar sesión primero."
            )

    @staticmethod
    def _read_json(
        response: httpx.Response,
    ) -> dict[str, Any]:
        try:
            data = response.json()
        except Exception as exc:
            raise BiwengerConnectionError(
                "Respuesta JSON no válida."
            ) from exc

        if not isinstance(data, dict):
            raise BiwengerConnectionError(
                "Respuesta inesperada: se esperaba un objeto JSON."
            )

        return data

    @staticmethod
    def _extract_error_detail(
        response: httpx.Response,
    ) -> str:
        try:
            data = response.json()

            if isinstance(data, dict):
                return str(
                    data.get("detail")
                    or data.get("message")
                    or data.get("error")
                    or data
                )
        except Exception:
            pass

        return response.text


def create_biwenger_client() -> BiwengerClient:
    if not settings.BIWENGER_EMAIL:
        raise BiwengerAuthenticationError(
            "Falta BIWENGER_EMAIL en el archivo .env."
        )

    if not settings.BIWENGER_PASSWORD:
        raise BiwengerAuthenticationError(
            "Falta BIWENGER_PASSWORD en el archivo .env."
        )

    return BiwengerClient(
        email=settings.BIWENGER_EMAIL,
        password=settings.BIWENGER_PASSWORD,
    )


__all__ = [
    "BiwengerAuthenticationError",
    "BiwengerClient",
    "BiwengerConnectionError",
    "BiwengerRequestError",
    "create_biwenger_client",
]
