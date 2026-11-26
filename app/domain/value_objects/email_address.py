"""Correo electrónico de la cuenta, único en el sistema."""

from dataclasses import dataclass

from app.domain.constants.user_constants import EMAIL_MAX, EMAIL_PATTERN
from app.domain.exceptions.user_exceptions import InvalidEmailException


@dataclass(frozen=True, slots=True)
class EmailAddress:
    value: str

    @classmethod
    def of(cls, raw: str | None) -> "EmailAddress":
        texto = (raw or "").strip().lower()
        if len(texto) > EMAIL_MAX or not EMAIL_PATTERN.match(texto):
            raise InvalidEmailException(f"'{raw}' no es un correo válido")
        return cls(texto)
