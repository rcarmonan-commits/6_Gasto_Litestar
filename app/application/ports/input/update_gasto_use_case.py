"""Puerto de entrada: modifica un gasto existente."""

from typing import Protocol

from app.application.dto.command.gasto_commands import UpdateGastoCommand
from app.application.dto.response.gasto_response import GastoResponse


class UpdateGastoUseCase(Protocol):
    def execute(self, request: UpdateGastoCommand) -> GastoResponse: ...
