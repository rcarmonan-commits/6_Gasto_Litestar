"""Puerto de entrada: registro público de una cuenta MEMBER."""

from typing import Protocol

from app.application.dto.command.user_commands import RegisterUserCommand
from app.application.dto.response.user_response import UserResponse


class RegisterUserUseCase(Protocol):
    def execute(self, request: RegisterUserCommand) -> UserResponse: ...
