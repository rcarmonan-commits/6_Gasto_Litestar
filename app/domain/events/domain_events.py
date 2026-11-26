"""Eventos de dominio: hechos del negocio que ya ocurrieron.

Se nombran en pasado. Quien los publica no sabe quién los escucha; así, por ejemplo,
el correo de bienvenida se engancha a UserCreated sin que el caso de uso de crear
cuentas sepa que existe el correo.
"""

from dataclasses import dataclass, field
from datetime import datetime

from app.common.helpers.clock import now_utc


@dataclass(frozen=True, slots=True, kw_only=True)
class DomainEvent:
    occurred_at: datetime = field(default_factory=now_utc)
    performed_by: str | None = None

    @property
    def name(self) -> str:
        return type(self).__name__

    def payload(self) -> dict[str, object]:
        return {}


@dataclass(frozen=True, slots=True, kw_only=True)
class GastoCreated(DomainEvent):
    gasto_id: int
    nombre_usuario: str
    valor_total_con_iva: str

    def payload(self) -> dict[str, object]:
        return {
            "gastoId": self.gasto_id,
            "nombreUsuario": self.nombre_usuario,
            "valorTotalConIVA": self.valor_total_con_iva,
        }


@dataclass(frozen=True, slots=True, kw_only=True)
class GastoUpdated(DomainEvent):
    gasto_id: int
    nombre_usuario: str

    def payload(self) -> dict[str, object]:
        return {"gastoId": self.gasto_id, "nombreUsuario": self.nombre_usuario}


@dataclass(frozen=True, slots=True, kw_only=True)
class GastoDeleted(DomainEvent):
    gasto_id: int
    nombre_usuario: str

    def payload(self) -> dict[str, object]:
        return {"gastoId": self.gasto_id, "nombreUsuario": self.nombre_usuario}


@dataclass(frozen=True, slots=True, kw_only=True)
class UserCreated(DomainEvent):
    user_id: int
    username: str
    email: str
    name: str
    role: str

    def payload(self) -> dict[str, object]:
        # El correo no viaja en el registro público de eventos.
        return {"userId": self.user_id, "username": self.username, "role": self.role}


@dataclass(frozen=True, slots=True, kw_only=True)
class UserUpdated(DomainEvent):
    user_id: int
    username: str

    def payload(self) -> dict[str, object]:
        return {"userId": self.user_id, "username": self.username}


@dataclass(frozen=True, slots=True, kw_only=True)
class UserDeleted(DomainEvent):
    user_id: int
    username: str

    def payload(self) -> dict[str, object]:
        return {"userId": self.user_id, "username": self.username}
