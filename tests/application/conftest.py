"""Fixtures de los casos de uso: adaptadores en memoria, sin HTTP ni base de datos."""

import pytest

from app.adapters.output.cache.in_memory_cache_adapter import InMemoryCacheAdapter
from app.adapters.output.persistence.memory.in_memory_adapters import (
    InMemoryGastoAdapter,
    InMemoryUserAdapter,
)
from app.adapters.output.queue.in_memory_event_publisher_adapter import (
    InMemoryEventPublisherAdapter,
)
from app.adapters.output.security.bcrypt_password_hasher_adapter import (
    BcryptPasswordHasherAdapter,
)
from app.application.services.user_account_support import UserAccountSupport
from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.value_objects.actor import Actor

# --- Para las pruebas de casos de uso: todo en memoria, sin base de datos ----------


class Memoria:
    """Los adaptadores en memoria y unos actores listos, para probar servicios."""

    def __init__(self) -> None:
        self.users = InMemoryUserAdapter()
        self.gastos = InMemoryGastoAdapter()
        self.cache = InMemoryCacheAdapter()
        self.events = InMemoryEventPublisherAdapter(asynchronous=False)
        self.hasher = BcryptPasswordHasherAdapter(rounds=4)
        self.support = UserAccountSupport(self.users, self.users, self.hasher)
        self.admin = self._cuenta("admin", UserRole.ADMIN)
        self.maria = self._cuenta("maria", UserRole.MEMBER)
        self.carlos = self._cuenta("carlos", UserRole.MEMBER)
        self.revisor = self._cuenta("revisor", UserRole.REVIEWER)

    def _cuenta(self, username: str, role: UserRole) -> Actor:
        user = self.support.build_new_user(
            username=username,
            name=f"Persona {username}",
            email=f"{username}@ejemplo.com",
            password="Clave2026x",
            role=role,
            status=UserStatus.ACTIVE,
        )
        return self.users.save(user).as_actor()


@pytest.fixture
def memoria() -> Memoria:
    return Memoria()
