"""Límite de intentos fallidos de inicio de sesión (OWASP A07).

Cinco fallos desde el mismo origen dentro de 15 minutos bloquean ese origen hasta que
la ventana se vacíe, y la API responde 429. Un login correcto limpia el contador.
Frena a quien intenta adivinar contraseñas por fuerza bruta.
"""

import threading
import time
from collections import deque

from app.domain.exceptions.domain_exception import DomainException


class TooManyAttemptsException(DomainException):
    code = "TOO_MANY_ATTEMPTS"

    def __init__(self, retry_after: int) -> None:
        super().__init__(
            f"Demasiados intentos fallidos. Espera {max(1, retry_after // 60)} minuto(s) e intenta de nuevo"
        )
        self.retry_after = retry_after


class LoginRateLimiter:
    def __init__(self, max_attempts: int = 5, window_seconds: int = 900) -> None:
        self._max = max_attempts
        self._window = window_seconds
        self._fallos: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, origen: str) -> None:
        ahora = time.monotonic()
        with self._lock:
            fallos = self._vigentes(origen, ahora)
            if len(fallos) >= self._max:
                espera = int(self._window - (ahora - fallos[0])) + 1
                raise TooManyAttemptsException(retry_after=espera)

    def record_failure(self, origen: str) -> None:
        ahora = time.monotonic()
        with self._lock:
            self._vigentes(origen, ahora).append(ahora)
            if len(self._fallos) > 10_000:  # tope de memoria ante un ataque distribuido
                self._fallos.clear()

    def reset(self, origen: str) -> None:
        with self._lock:
            self._fallos.pop(origen, None)

    def _vigentes(self, origen: str, ahora: float) -> deque[float]:
        fallos = self._fallos.setdefault(origen, deque())
        while fallos and ahora - fallos[0] > self._window:
            fallos.popleft()
        return fallos
