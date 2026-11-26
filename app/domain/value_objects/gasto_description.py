"""Descripción opcional del gasto."""

from dataclasses import dataclass

from app.domain.constants.gasto_constants import DESCRIPCION_MAX
from app.domain.exceptions.gasto_exceptions import InvalidGastoDescriptionException


@dataclass(frozen=True, slots=True)
class GastoDescription:
    value: str | None

    @classmethod
    def of(cls, raw: str | None) -> "GastoDescription":
        texto = (raw or "").strip()
        if len(texto) > DESCRIPCION_MAX:
            raise InvalidGastoDescriptionException(
                f"La descripción admite máximo {DESCRIPCION_MAX} caracteres"
            )
        # Una descripción vacía se guarda como ausente, no como cadena en blanco.
        return cls(texto or None)
