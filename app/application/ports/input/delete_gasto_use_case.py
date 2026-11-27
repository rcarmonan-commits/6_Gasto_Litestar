"""Puerto de entrada: elimina un gasto."""

from typing import Protocol

from app.application.dto.command.gasto_commands import DeleteGastoCommand


class DeleteGastoUseCase(Protocol):
    def execute(self, request: DeleteGastoCommand) -> None: ...
