"""Puerto de entrada: listado paginado de gastos con ocho filtros combinables."""

from typing import Protocol

from app.application.dto.queries.gasto_queries import GetAllGastosQuery
from app.application.dto.response.page_response import PageResponse


class GetAllGastosUseCase(Protocol):
    def execute(self, request: GetAllGastosQuery) -> PageResponse: ...
