"""Roles del sistema.

ADMIN gestiona cuentas, ve y modifica todos los gastos y es el único que borra.
MEMBER es el usuario común: registra y edita solo sus propios gastos.
REVIEWER audita: lee todos los gastos y los reportes, pero no escribe nada.
"""

from enum import StrEnum

from app.domain.exceptions.user_exceptions import InvalidRoleException


class UserRole(StrEnum):
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"
    REVIEWER = "REVIEWER"

    @classmethod
    def from_name(cls, value: str) -> "UserRole":
        try:
            return cls(value.strip().upper())
        except (ValueError, AttributeError) as exc:
            validos = ", ".join(role.value for role in cls)
            raise InvalidRoleException(f"El rol '{value}' no existe. Usa uno de estos: {validos}") from exc
