"""Puertos de salida para las cuentas, segregados por operación.

Principio de segregación de interfaces (la I de SOLID): cada caso de uso depende solo
de lo que usa. El servicio que consulta una cuenta no ve el método que la borra. Un
único adaptador de base de datos los implementa todos, y otro en memoria también.
"""

from typing import Protocol

from app.domain.models.gasto_search_criteria import PageRequest
from app.domain.models.page_result import PageResult
from app.domain.models.user import User


class SaveUserPort(Protocol):
    def save(self, user: User) -> User:
        """Inserta si no tiene id, actualiza si lo tiene. Devuelve la cuenta guardada."""
        ...


class GetUserByIdPort(Protocol):
    def find_by_id(self, user_id: int) -> User | None: ...


class GetUserByUsernamePort(Protocol):
    def find_by_username(self, username: str) -> User | None: ...


class GetUserByEmailPort(Protocol):
    def find_by_email(self, email: str) -> User | None: ...


class GetAllUsersPort(Protocol):
    def find_all(self, page: PageRequest) -> PageResult[User]: ...

    def count_by_role(self) -> dict[str, int]: ...


class CountActiveAdminsPort(Protocol):
    def count_active_admins(self) -> int: ...


class DeleteUserPort(Protocol):
    def delete(self, user_id: int) -> None: ...
