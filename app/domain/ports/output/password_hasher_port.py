"""Puerto de salida para convertir contraseñas en hash y verificarlas."""

from typing import Protocol

from app.domain.value_objects.plain_password import PlainPassword


class PasswordHasherPort(Protocol):
    def hash(self, password: PlainPassword) -> str: ...

    def verify(self, candidate: str, password_hash: str) -> bool: ...
