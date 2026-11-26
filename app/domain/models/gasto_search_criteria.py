"""Los ocho filtros del listado de gastos. Todos son opcionales y se combinan con Y."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from app.domain.constants.iva_rate import IvaRate
from app.domain.exceptions.domain_exception import InvalidValueException

if TYPE_CHECKING:
    from app.domain.models.gasto import Gasto


@dataclass(frozen=True, slots=True)
class GastoSearchCriteria:
    nombre_usuario: str | None = None
    fecha_desde: date | None = None
    fecha_hasta: date | None = None
    lugar: str | None = None
    tarifa_iva: IvaRate | None = None
    monto_minimo: Decimal | None = None
    monto_maximo: Decimal | None = None
    texto: str | None = None

    def __post_init__(self) -> None:
        # Un rango al revés no es "sin resultados", es una consulta mal hecha.
        if self.fecha_desde and self.fecha_hasta and self.fecha_desde > self.fecha_hasta:
            raise InvalidValueException("fechaDesde no puede ser posterior a fechaHasta")
        for nombre, monto in (("montoMinimo", self.monto_minimo), ("montoMaximo", self.monto_maximo)):
            if monto is not None and monto < 0:
                raise InvalidValueException(f"{nombre} no puede ser negativo")
        if (
            self.monto_minimo is not None
            and self.monto_maximo is not None
            and self.monto_minimo > self.monto_maximo
        ):
            raise InvalidValueException("montoMinimo no puede ser mayor que montoMaximo")

    def matches(self, gasto: "Gasto") -> bool:
        """La misma regla que aplica el SQL, escrita para filtrar en memoria."""
        if self.nombre_usuario and not gasto.belongs_to(self.nombre_usuario.lower()):
            return False
        if self.fecha_desde and gasto.fecha.value < self.fecha_desde:
            return False
        if self.fecha_hasta and gasto.fecha.value > self.fecha_hasta:
            return False
        if self.lugar and self.lugar.lower() not in gasto.lugar.value.lower():
            return False
        if self.tarifa_iva and gasto.tarifa_iva is not self.tarifa_iva:
            return False
        if self.monto_minimo is not None and gasto.valor_total_con_iva < self.monto_minimo:
            return False
        if self.monto_maximo is not None and gasto.valor_total_con_iva > self.monto_maximo:
            return False
        if self.texto:
            descripcion = (gasto.descripcion.value or "").lower()
            if self.texto.lower() not in descripcion and self.texto.lower() not in gasto.lugar.value.lower():
                return False
        return True

    def restricted_to(self, username: str) -> "GastoSearchCriteria":
        """La misma consulta, pero obligada a la cuenta de quien pregunta."""
        return GastoSearchCriteria(
            nombre_usuario=username,
            fecha_desde=self.fecha_desde,
            fecha_hasta=self.fecha_hasta,
            lugar=self.lugar,
            tarifa_iva=self.tarifa_iva,
            monto_minimo=self.monto_minimo,
            monto_maximo=self.monto_maximo,
            texto=self.texto,
        )


@dataclass(frozen=True, slots=True)
class PageRequest:
    page: int = 1
    size: int = 20

    def __post_init__(self) -> None:
        if self.page < 1:
            raise InvalidValueException("page empieza en 1")
        if not 1 <= self.size <= 100:
            raise InvalidValueException("size debe estar entre 1 y 100")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size
