"""Comandos sobre gastos.

Los importes llegan como Decimal ya parseado; validar que tengan sentido es trabajo del
dominio, no de este objeto. Aquí solo viaja la intención.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.value_objects.actor import Actor


@dataclass(frozen=True, slots=True)
class GastoData:
    """Los atributos del ejercicio, tal como los manda el cliente."""

    fecha: date
    valor_total_sin_iva: Decimal
    lugar: str
    iva_total: Decimal | None = None
    valor_total_con_iva: Decimal | None = None
    tarifa_iva: str | None = None
    descripcion: str | None = None
    nombre_usuario: str | None = None  # si no llega, el gasto es de quien lo registra


@dataclass(frozen=True, slots=True)
class CreateGastoCommand:
    actor: Actor
    data: GastoData


@dataclass(frozen=True, slots=True)
class UpdateGastoCommand:
    actor: Actor
    gasto_id: int
    data: GastoData


@dataclass(frozen=True, slots=True)
class DeleteGastoCommand:
    actor: Actor
    gasto_id: int
