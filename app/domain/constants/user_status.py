"""Estado de una cuenta. Una cuenta inactiva no puede iniciar sesión ni recibir gastos."""

from enum import StrEnum

from app.domain.exceptions.user_exceptions import InvalidStatusException


class UserStatus(StrEnum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"

    @classmethod
    def from_name(cls, value: str) -> "UserStatus":
        try:
            return cls(value.strip().upper())
        except (ValueError, AttributeError) as exc:
            raise InvalidStatusException(f"El estado '{value}' no existe. Usa ACTIVE o INACTIVE") from exc
