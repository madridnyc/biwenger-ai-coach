class APIClientError(Exception):
    """Error general producido por un cliente HTTP externo."""


class APIConnectionError(APIClientError):
    """No se pudo establecer comunicación con la API."""


class APIResponseError(APIClientError):
    """La API respondió con un código HTTP de error."""

    def __init__(
        self,
        message: str,
        status_code: int,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code