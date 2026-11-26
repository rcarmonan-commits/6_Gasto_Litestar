"""Fecha en que se hizo el gasto."""

from dataclasses import dataclass
from datetime import date

from app.common.helpers.clock import today_in_colombia
from app.domain.constants.gasto_constants import FECHA_MINIMA
from app.domain.exceptions.gasto_exceptions import InvalidGastoDateException


@dataclass(frozen=True, slots=True)
class GastoDate:
    value: date

    @classmethod
    def of(cls, value: date, today: date | None = None) -> "GastoDate":
        """Un gasto ya ocurrió: no puede tener fecha futura en hora de Colombia."""
        if not isinstance(value, date):
            raise InvalidGastoDateException("La fecha del gasto es obligatoria")
        hoy = today or today_in_colombia()
        if value > hoy:
            raise InvalidGastoDateException(
                f"La fecha {value.isoformat()} es futura: un gasto se registra cuando ya ocurrió"
            )
        if value < FECHA_MINIMA:
            raise InvalidGastoDateException(f"La fecha no puede ser anterior a {FECHA_MINIMA.isoformat()}")
        return cls(value)

    @classmethod
    def reconstitute(cls, value: date) -> "GastoDate":
        """Para lo que ya está guardado: no se revalida contra el día de hoy."""
        return cls(value)
