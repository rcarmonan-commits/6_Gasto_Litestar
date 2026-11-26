"""Identificador de la cuenta. Es el valor que cada gasto guarda en nombreUsuario."""

from dataclasses import dataclass

from app.domain.constants.user_constants import USERNAME_MAX, USERNAME_MIN, USERNAME_PATTERN
from app.domain.exceptions.user_exceptions import InvalidUsernameException


@dataclass(frozen=True, slots=True)
class Username:
    value: str

    @classmethod
    def of(cls, raw: str | None) -> "Username":
        texto = (raw or "").strip().lower()
        if not USERNAME_MIN <= len(texto) <= USERNAME_MAX or not USERNAME_PATTERN.match(texto):
            raise InvalidUsernameException(
                f"El usuario debe tener entre {USERNAME_MIN} y {USERNAME_MAX} caracteres: "
                "letras minúsculas, números, punto, guion o guion bajo, sin empezar ni "
                "terminar en símbolo"
            )
        return cls(texto)
