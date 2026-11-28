"""Puerto de entrada: una persona cambia su nombre, su correo o su contraseña."""

from typing import Protocol

from app.application.dto.command.user_commands import UpdateProfileCommand
from app.application.dto.response.user_response import UserResponse


class UpdateProfileUseCase(Protocol):
    def execute(self, request: UpdateProfileCommand) -> UserResponse: ...
