"""Caché en memoria con tiempo de vida por entrada.

Detrás del CachePort podría estar Redis; para un solo proceso en Render basta la
memoria. Cambiarlo sería escribir otro adaptador, sin tocar los casos de uso.
"""

import threading
import time
from collections.abc import Callable
from datetime import timedelta


class InMemoryCacheAdapter:
    def __init__(self, max_entries: int = 500) -> None:
        self._data: dict[str, tuple[float, object]] = {}
        self._lock = threading.Lock()
        self._max_entries = max_entries

    def get_or_compute[T](self, key: str, ttl: timedelta, supplier: Callable[[], T]) -> T:
        ahora = time.monotonic()
        with self._lock:
            entrada = self._data.get(key)
            if entrada and entrada[0] > ahora:
                return entrada[1]  # type: ignore[return-value]

        # El cálculo va fuera del candado: una consulta lenta no frena a los demás.
        valor = supplier()
        with self._lock:
            if len(self._data) >= self._max_entries:
                self._purge_expired(ahora)
                if len(self._data) >= self._max_entries:
                    self._data.pop(next(iter(self._data)))  # sale el más antiguo
            self._data[key] = (ahora + ttl.total_seconds(), valor)
        return valor

    def evict_prefix(self, prefix: str) -> None:
        with self._lock:
            for clave in [k for k in self._data if k.startswith(prefix)]:
                del self._data[clave]

    def _purge_expired(self, ahora: float) -> None:
        for clave in [k for k, (vence, _) in self._data.items() if vence <= ahora]:
            del self._data[clave]
