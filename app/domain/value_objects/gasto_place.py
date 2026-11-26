"""Lugar donde se hizo el gasto (comercio, ciudad, establecimiento)."""

from dataclasses import dataclass

from app.domain.constants.gasto_constants import LUGAR_MAX, LUGAR_MIN
from app.domain.exceptions.gasto_exceptions import InvalidGastoPlaceException


@dataclass(frozen=True, slots=True)
class GastoPlace:
    value: str

    @classmethod
    def of(cls, raw: str | None) -> "GastoPlace":
        texto = " ".join((raw or "").split())  # quita espacios repetidos y en los bordes
        if not LUGAR_MIN <= len(texto) <= LUGAR_MAX:
            raise InvalidGastoPlaceException(
                f"El lugar debe tener entre {LUGAR_MIN} y {LUGAR_MAX} caracteres"
            )
        return cls(texto)
