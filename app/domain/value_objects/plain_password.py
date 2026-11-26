"""Contraseña en claro, solo mientras viaja hacia el hash.

Nunca se guarda ni se devuelve: el objeto existe para aplicar la política de
contraseñas antes de pasarla al puerto que la convierte en hash.
"""

from dataclasses import dataclass, field

from app.domain.constants.user_constants import PASSWORD_MAX, PASSWORD_MIN
from app.domain.exceptions.user_exceptions import WeakPasswordException


@dataclass(frozen=True, slots=True)
class PlainPassword:
    # repr=False: si alguien imprime el objeto en un log, la contraseña no aparece.
    value: str = field(repr=False)

    @classmethod
    def of(cls, raw: str | None) -> "PlainPassword":
        texto = raw or ""
        if len(texto) < PASSWORD_MIN:
            raise WeakPasswordException(f"La contraseña debe tener al menos {PASSWORD_MIN} caracteres")
        if len(texto.encode("utf-8")) > PASSWORD_MAX:
            raise WeakPasswordException(f"La contraseña admite máximo {PASSWORD_MAX} bytes")
        if not any(c.isalpha() for c in texto) or not any(c.isdigit() for c in texto):
            raise WeakPasswordException("La contraseña debe combinar letras y números")
        return cls(texto)
