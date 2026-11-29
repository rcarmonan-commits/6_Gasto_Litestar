"""Cola de eventos de dominio en memoria.

Guarda los últimos eventos con un tope fijo (así la memoria no crece sin límite) y los
reparte a sus suscriptores en un hilo aparte: si un suscriptor tarda, por ejemplo al
mandar un correo, la respuesta HTTP no lo espera.
"""

import logging
import threading
from collections import deque
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from app.domain.events.domain_events import DomainEvent

log = logging.getLogger(__name__)


class InMemoryEventPublisherAdapter:
    def __init__(self, max_events: int = 200, asynchronous: bool = True) -> None:
        self._events: deque[DomainEvent] = deque(maxlen=max_events)
        self._handlers: dict[type[DomainEvent], list[Callable[[Any], None]]] = {}
        self._lock = threading.Lock()
        self._executor = (
            ThreadPoolExecutor(max_workers=1, thread_name_prefix="eventos") if asynchronous else None
        )

    def subscribe(self, event_type: type[DomainEvent], handler: Callable[[Any], None]) -> None:
        with self._lock:
            self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, event: DomainEvent) -> None:
        with self._lock:
            self._events.append(event)
            handlers = list(self._handlers.get(type(event), []))
        for handler in handlers:
            if self._executor:
                self._executor.submit(self._safe_call, handler, event)
            else:
                self._safe_call(handler, event)

    def recent(self, limit: int) -> list[DomainEvent]:
        with self._lock:
            return list(self._events)[-limit:][::-1]  # el más reciente primero

    def shutdown(self) -> None:
        if self._executor:
            self._executor.shutdown(wait=True)

    @staticmethod
    def _safe_call(handler: Callable[[Any], None], event: DomainEvent) -> None:
        try:
            handler(event)
        except Exception:  # un suscriptor roto no afecta a los demás
            log.exception("Falló el manejador del evento %s", event.name)
