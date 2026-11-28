"""Respuestas sobre gastos."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class GastoResponse:
    id: int
    fecha: date
    valor_total_sin_iva: Decimal
    iva_total: Decimal
    valor_total_con_iva: Decimal
    nombre_usuario: str
    lugar: str
    descripcion: str | None
    tarifa_iva: str | None
    tarifa_efectiva: Decimal
    created_at: datetime | None
    updated_at: datetime | None


@dataclass(frozen=True, slots=True)
class GastoConversionResponse:
    """El gasto en dólares, a la TRM vigente el día en que se hizo."""

    gasto_id: int
    fecha: date
    valor_total_con_iva: Decimal
    trm_disponible: bool
    trm: Decimal | None
    vigencia_desde: date | None
    vigencia_hasta: date | None
    valor_en_usd: Decimal | None
    fuente: str
    mensaje: str


@dataclass(frozen=True, slots=True)
class CatalogItemResponse:
    codigo: str
    descripcion: str
    porcentaje: Decimal | None = None


@dataclass(frozen=True, slots=True)
class CatalogsResponse:
    tarifas_iva: list[CatalogItemResponse]
    roles: list[CatalogItemResponse]
    estados: list[CatalogItemResponse]
