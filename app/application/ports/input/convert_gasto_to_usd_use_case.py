"""Puerto de entrada: expresa un gasto en dólares a la TRM del día en que se hizo."""

from typing import Protocol

from app.application.dto.queries.gasto_queries import ConvertGastoToUsdQuery
from app.application.dto.response.gasto_response import GastoConversionResponse


class ConvertGastoToUsdUseCase(Protocol):
    def execute(self, request: ConvertGastoToUsdQuery) -> GastoConversionResponse: ...
