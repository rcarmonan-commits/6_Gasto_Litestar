"""Puerto de entrada: convierte un JWT en el actor que hace la petición, o lo rechaza."""

from typing import Protocol

from app.application.dto.request.auth_requests import AuthenticateRequest
from app.domain.value_objects.actor import Actor


class AuthenticateUseCase(Protocol):
    def execute(self, request: AuthenticateRequest) -> Actor: ...
