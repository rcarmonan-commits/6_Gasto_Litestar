"""Puerto de entrada: un administrador modifica una cuenta."""

from typing import Protocol

from app.application.dto.command.user_commands import UpdateUserCommand
from app.application.dto.response.user_response import UserResponse


class UpdateUserUseCase(Protocol):
    def execute(self, request: UpdateUserCommand) -> UserResponse: ...
