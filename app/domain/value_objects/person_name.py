"""Nombre con el que se presenta la persona dueña de la cuenta."""

from dataclasses import dataclass

from app.domain.constants.user_constants import NAME_MAX, NAME_MIN
from app.domain.exceptions.user_exceptions import InvalidPersonNameException


@dataclass(frozen=True, slots=True)
class PersonName:
    value: str

    @classmethod
    def of(cls, raw: str | None) -> "PersonName":
        texto = " ".join((raw or "").split())
        if not NAME_MIN <= len(texto) <= NAME_MAX:
            raise InvalidPersonNameException(f"El nombre debe tener entre {NAME_MIN} y {NAME_MAX} caracteres")
        return cls(texto)
