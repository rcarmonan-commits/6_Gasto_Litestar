"""Lo que el adaptador escribe en la base: valores planos, sin objetos del dominio."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class UserPersistenceRequest:
    id: int | None
    username: str
    nombre: str
    email: str
    password_hash: str
    rol: str
    estado: str


@dataclass(frozen=True, slots=True)
class GastoPersistenceRequest:
    id: int | None
    fecha: date
    valor_total_sin_iva: Decimal
    iva_total: Decimal
    valor_total_con_iva: Decimal
    tarifa_iva: str | None
    nombre_usuario: str
    lugar: str
    descripcion: str | None
