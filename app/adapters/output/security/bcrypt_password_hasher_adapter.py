"""Hash de contraseñas con bcrypt.

bcrypt es lento a propósito y le agrega una sal distinta a cada hash: dos personas con
la misma contraseña quedan con hashes diferentes, y probar millones de claves contra
una base robada se vuelve impráctico (OWASP A02).
"""

import bcrypt

from app.domain.value_objects.plain_password import PlainPassword


class BcryptPasswordHasherAdapter:
    def __init__(self, rounds: int = 12) -> None:
        self._rounds = rounds

    def hash(self, password: PlainPassword) -> str:
        return bcrypt.hashpw(password.value.encode("utf-8"), bcrypt.gensalt(self._rounds)).decode("ascii")

    def verify(self, candidate: str, password_hash: str) -> bool:
        try:
            # checkpw compara en tiempo constante: no filtra cuántos caracteres coinciden.
            return bcrypt.checkpw(candidate.encode("utf-8")[:72], password_hash.encode("ascii"))
        except ValueError:
            return False
