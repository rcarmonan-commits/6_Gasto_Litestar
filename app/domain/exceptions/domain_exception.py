"""Excepciones base del dominio.

Cada familia representa una forma distinta de romper el negocio. El dominio no sabe
nada de HTTP: es el punto de entrada REST el que traduce cada familia a un código
(422, 404, 409, 403, 401). Así la misma regla serviría igual detrás de otra interfaz.
"""


class DomainException(Exception):
    """Toda regla del caso que se incumple termina en una subclase de esta."""

    code = "DOMAIN_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidValueException(DomainException):
    """El dato llegó bien formado pero el negocio no lo admite."""

    code = "INVALID_VALUE"


class NotFoundException(DomainException):
    code = "NOT_FOUND"


class ConflictException(DomainException):
    """La operación choca con el estado actual de los datos."""

    code = "CONFLICT"


class AccessDeniedException(DomainException):
    """Quien pide la operación está autenticado, pero su rol no le alcanza."""

    code = "ACCESS_DENIED"


class AuthenticationException(DomainException):
    """No se sabe quién es, o lo que presentó no sirve para demostrarlo."""

    code = "UNAUTHENTICATED"
