"""Lo que el adaptador lee de la base: una fila ya desligada de la sesión de SQLAlchemy."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class UserPersistenceResponse:
    id: int
    username: str
    nombre: str
    email: str
    password_hash: str
    rol: str
    estado: str
    creado_en: datetime
    actualizado_en: datetime


@dataclass(frozen=True, slots=True)
class GastoPersistenceResponse:
    id: int
    fecha: date
    valor_total_sin_iva: Decimal
    iva_total: Decimal
    valor_total_con_iva: Decimal
    tarifa_iva: str | None
    nombre_usuario: str
    lugar: str
    descripcion: str | None
    creado_en: datetime
    actualizado_en: datetime
