class DomainError(Exception):
    """Error base para la lógica de negocio."""


class PlayerNotFoundError(DomainError):
    """El jugador solicitado no existe."""


class InvalidScoreWeightsError(DomainError):
    """La configuración de pesos del score no es válida."""