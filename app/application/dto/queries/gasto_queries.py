"""Consultas sobre gastos y sus reportes."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.value_objects.actor import Actor


@dataclass(frozen=True, slots=True)
class GetGastoByIdQuery:
    actor: Actor
    gasto_id: int


@dataclass(frozen=True, slots=True)
class GastoFilters:
    """Los ocho filtros del listado, sin interpretar todavía."""

    nombre_usuario: str | None = None
    fecha_desde: date | None = None
    fecha_hasta: date | None = None
    lugar: str | None = None
    tarifa_iva: str | None = None
    monto_minimo: Decimal | None = None
    monto_maximo: Decimal | None = None
    texto: str | None = None


@dataclass(frozen=True, slots=True)
class GetAllGastosQuery:
    actor: Actor
    filters: GastoFilters
    page: int = 1
    size: int = 20


@dataclass(frozen=True, slots=True)
class ConvertGastoToUsdQuery:
    actor: Actor
    gasto_id: int


# --- Reportes: cada uno con su propio juego de filtros -----------------------------


@dataclass(frozen=True, slots=True)
class IvaReportQuery:
    actor: Actor
    desde: date | None = None
    hasta: date | None = None
    tarifa_iva: str | None = None


@dataclass(frozen=True, slots=True)
class PlaceReportQuery:
    actor: Actor
    lugar: str | None = None
    desde: date | None = None
    hasta: date | None = None


@dataclass(frozen=True, slots=True)
class UserReportQuery:
    actor: Actor
    nombre_usuario: str | None = None
    monto_minimo: Decimal | None = None
    monto_maximo: Decimal | None = None


@dataclass(frozen=True, slots=True)
class MonthlyReportQuery:
    actor: Actor
    desde: date | None = None
    hasta: date | None = None


@dataclass(frozen=True, slots=True)
class TopReportQuery:
    actor: Actor
    limite: int = 5
    lugar: str | None = None


@dataclass(frozen=True, slots=True)
class DetailReportQuery:
    actor: Actor
    filters: GastoFilters


@dataclass(frozen=True, slots=True)
class RoleReportQuery:
    actor: Actor
