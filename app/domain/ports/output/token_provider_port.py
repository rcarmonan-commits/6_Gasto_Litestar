"""Puerto de salida para emitir y validar los tokens de sesión."""

from dataclasses import dataclass
from typing import Protocol

from app.domain.value_objects.actor import Actor


@dataclass(frozen=True, slots=True)
class IssuedToken:
    token: str
    expires_in: int  # segundos


class TokenProviderPort(Protocol):
    def issue(self, actor: Actor) -> IssuedToken: ...

    def verify(self, token: str) -> Actor:
        """Devuelve quién es el portador o lanza InvalidTokenException."""
        ...
