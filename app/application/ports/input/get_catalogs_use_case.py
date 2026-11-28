"""Puerto de entrada: valores válidos de tarifas de IVA, roles y estados."""

from typing import Protocol

from app.application.dto.response.gasto_response import CatalogsResponse


class GetCatalogsUseCase(Protocol):
    def execute(self) -> CatalogsResponse: ...
