"""Puertos de salida hacia servicios técnicos: caché, cola de eventos, correo y TRM.

Los casos de uso no saben si detrás hay memoria, Redis, una pasarela HTTPS o una API
pública. Solo conocen estos contratos, y cada uno se puede cambiar sin tocarlos.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any, Protocol

from app.domain.events.domain_events import DomainEvent


class CachePort(Protocol):
    def get_or_compute[T](self, key: str, ttl: timedelta, supplier: Callable[[], T]) -> T:
        """Devuelve lo guardado o lo calcula, lo guarda y lo devuelve."""
        ...

    def evict_prefix(self, prefix: str) -> None: ...


class DomainEventPublisherPort(Protocol):
    def publish(self, event: DomainEvent) -> None: ...

    def subscribe(self, event_type: type[DomainEvent], handler: Callable[[Any], None]) -> None: ...

    def recent(self, limit: int) -> list[DomainEvent]: ...


@dataclass(frozen=True, slots=True)
class EmailMessage:
    to: str
    subject: str
    body: str


class EmailSenderPort(Protocol):
    def send(self, message: EmailMessage) -> None: ...


@dataclass(frozen=True, slots=True)
class ExchangeRate:
    valor: Decimal
    vigente_desde: date
    vigente_hasta: date
    fuente: str


class ExchangeRatePort(Protocol):
    def trm_for(self, day: date) -> ExchangeRate | None:
        """TRM vigente ese día, o None si el servicio externo no responde."""
        ...
