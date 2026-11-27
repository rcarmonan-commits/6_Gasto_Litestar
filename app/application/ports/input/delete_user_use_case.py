"""Puerto de entrada: un administrador elimina una cuenta sin gastos."""

from typing import Protocol

from app.application.dto.command.user_commands import DeleteUserCommand


class DeleteUserUseCase(Protocol):
    def execute(self, request: DeleteUserCommand) -> None: ...
