"""Adaptadores en memoria para cuentas y gastos.

Implementan exactamente los mismos puertos que los de MySQL. Se usan en las pruebas de
los casos de uso, que así corren en milisegundos y sin base de datos. Que se puedan
intercambiar sin tocar un solo servicio es el principio de sustitución de Liskov.
"""

import copy
import threading
from itertools import count

from app.common.helpers.clock import now_utc
from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.models.gasto import Gasto
from app.domain.models.gasto_search_criteria import GastoSearchCriteria, PageRequest
from app.domain.models.page_result import PageResult
from app.domain.models.user import User


class InMemoryUserAdapter:
    def __init__(self) -> None:
        self._rows: dict[int, User] = {}
        self._ids = count(1)
        self._lock = threading.Lock()

    def save(self, user: User) -> User:
        with self._lock:
            guardado = copy.deepcopy(user)
            ahora = now_utc()
            if guardado.id is None:
                guardado.id = next(self._ids)
                guardado.created_at = ahora
            guardado.updated_at = ahora
            self._rows[guardado.id] = guardado
            return copy.deepcopy(guardado)

    def find_by_id(self, user_id: int) -> User | None:
        user = self._rows.get(user_id)
        return copy.deepcopy(user) if user else None

    def find_by_username(self, username: str) -> User | None:
        return self._first(lambda u: u.username.value == username.lower())

    def find_by_email(self, email: str) -> User | None:
        return self._first(lambda u: u.email.value == email.lower())

    def find_all(self, page: PageRequest) -> PageResult[User]:
        todos = sorted(self._rows.values(), key=lambda u: u.id or 0)
        items = [copy.deepcopy(u) for u in todos[page.offset : page.offset + page.size]]
        return PageResult(items=items, total=len(todos), page=page.page, size=page.size)

    def count_by_role(self) -> dict[str, int]:
        conteo: dict[str, int] = {}
        for user in self._rows.values():
            conteo[user.role.value] = conteo.get(user.role.value, 0) + 1
        return conteo

    def count_active_admins(self) -> int:
        return sum(
            1 for u in self._rows.values() if u.role is UserRole.ADMIN and u.status is UserStatus.ACTIVE
        )

    def delete(self, user_id: int) -> None:
        with self._lock:
            self._rows.pop(user_id, None)

    def _first(self, condicion) -> User | None:  # noqa: ANN001
        for user in self._rows.values():
            if condicion(user):
                return copy.deepcopy(user)
        return None


class InMemoryGastoAdapter:
    def __init__(self) -> None:
        self._rows: dict[int, Gasto] = {}
        self._ids = count(1)
        self._lock = threading.Lock()

    def save(self, gasto: Gasto) -> Gasto:
        with self._lock:
            guardado = copy.deepcopy(gasto)
            ahora = now_utc()
            if guardado.id is None:
                guardado.id = next(self._ids)
                guardado.created_at = ahora
            guardado.updated_at = ahora
            self._rows[guardado.id] = guardado
            return copy.deepcopy(guardado)

    def find_by_id(self, gasto_id: int) -> Gasto | None:
        gasto = self._rows.get(gasto_id)
        return copy.deepcopy(gasto) if gasto else None

    def search(self, criteria: GastoSearchCriteria, page: PageRequest) -> PageResult[Gasto]:
        todos = sorted(
            self.find_all_matching(criteria),
            key=lambda g: (g.fecha.value, g.id or 0),
            reverse=True,
        )
        return PageResult(
            items=todos[page.offset : page.offset + page.size],
            total=len(todos),
            page=page.page,
            size=page.size,
        )

    def find_all_matching(self, criteria: GastoSearchCriteria) -> list[Gasto]:
        return [copy.deepcopy(g) for g in self._rows.values() if criteria.matches(g)]

    def count_by_owner(self, username: str) -> int:
        return sum(1 for g in self._rows.values() if g.belongs_to(username))

    def delete(self, gasto_id: int) -> None:
        with self._lock:
            self._rows.pop(gasto_id, None)
