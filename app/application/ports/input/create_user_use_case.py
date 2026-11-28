"""Puerto de entrada: un administrador crea una cuenta con el rol que elija."""

from typing import Protocol

from app.application.dto.command.user_commands import CreateUserCommand
from app.application.dto.response.user_response import UserResponse


class CreateUserUseCase(Protocol):
    def execute(self, request: CreateUserCommand) -> UserResponse: ...
