"""Puerto de entrada: registra un gasto aplicando la regla del IVA."""

from typing import Protocol

from app.application.dto.command.gasto_commands import CreateGastoCommand
from app.application.dto.response.gasto_response import GastoResponse


class CreateGastoUseCase(Protocol):
    def execute(self, request: CreateGastoCommand) -> GastoResponse: ...
