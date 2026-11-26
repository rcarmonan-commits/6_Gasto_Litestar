"""Puertos de salida para los gastos, segregados por operación."""

from typing import Protocol

from app.domain.models.gasto import Gasto
from app.domain.models.gasto_search_criteria import GastoSearchCriteria, PageRequest
from app.domain.models.page_result import PageResult


class SaveGastoPort(Protocol):
    def save(self, gasto: Gasto) -> Gasto: ...


class GetGastoByIdPort(Protocol):
    def find_by_id(self, gasto_id: int) -> Gasto | None: ...


class SearchGastosPort(Protocol):
    def search(self, criteria: GastoSearchCriteria, page: PageRequest) -> PageResult[Gasto]:
        """Una página del listado, del gasto más reciente al más antiguo."""
        ...

    def find_all_matching(self, criteria: GastoSearchCriteria) -> list[Gasto]:
        """Todos los que cumplen los filtros, sin paginar: alimenta los reportes."""
        ...


class CountGastosByOwnerPort(Protocol):
    def count_by_owner(self, username: str) -> int: ...


class DeleteGastoPort(Protocol):
    def delete(self, gasto_id: int) -> None: ...
