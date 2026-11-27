"""Puerto de entrada: abre sesión: valida las credenciales y entrega un JWT."""

from typing import Protocol

from app.application.dto.request.auth_requests import LoginRequest
from app.application.dto.response.user_response import TokenResponse


class LoginUseCase(Protocol):
    def execute(self, request: LoginRequest) -> TokenResponse: ...
