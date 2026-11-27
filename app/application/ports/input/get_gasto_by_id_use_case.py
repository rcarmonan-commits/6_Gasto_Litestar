"""Puerto de entrada: consulta un gasto por su id."""

from typing import Protocol

from app.application.dto.queries.gasto_queries import GetGastoByIdQuery
from app.application.dto.response.gasto_response import GastoResponse


class GetGastoByIdUseCase(Protocol):
    def execute(self, request: GetGastoByIdQuery) -> GastoResponse: ...
