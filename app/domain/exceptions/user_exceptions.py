"""Reglas de las cuentas de usuario que se pueden romper."""

from app.domain.exceptions.domain_exception import (
    AuthenticationException,
    ConflictException,
    InvalidValueException,
    NotFoundException,
)


class InvalidUsernameException(InvalidValueException):
    code = "INVALID_USERNAME"


class InvalidEmailException(InvalidValueException):
    code = "INVALID_EMAIL"


class InvalidPersonNameException(InvalidValueException):
    code = "INVALID_NAME"


class WeakPasswordException(InvalidValueException):
    code = "WEAK_PASSWORD"


class InvalidRoleException(InvalidValueException):
    code = "INVALID_ROLE"


class InvalidStatusException(InvalidValueException):
    code = "INVALID_STATUS"


class UserNotFoundException(NotFoundException):
    code = "USER_NOT_FOUND"


class UserAlreadyExistsException(ConflictException):
    code = "USER_ALREADY_EXISTS"


class UserHasGastosException(ConflictException):
    """Borrar la cuenta dejaría gastos sin dueño: se conserva el registro contable."""

    code = "USER_HAS_GASTOS"


class LastAdminException(ConflictException):
    """El sistema nunca puede quedarse sin un administrador activo."""

    code = "LAST_ADMIN"


class SelfDeletionException(ConflictException):
    code = "SELF_DELETION"


class InvalidCredentialsException(AuthenticationException):
    code = "INVALID_CREDENTIALS"

    def __init__(self) -> None:
        # El mensaje es el mismo si falla el usuario o la contraseña: no se le
        # regala a nadie la pista de cuáles cuentas existen.
        super().__init__("Usuario o contraseña incorrectos")


class InvalidTokenException(AuthenticationException):
    code = "INVALID_TOKEN"
