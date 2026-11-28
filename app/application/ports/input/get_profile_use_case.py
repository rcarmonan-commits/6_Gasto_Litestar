"""Puerto de entrada: devuelve la cuenta de quien pregunta."""

from typing import Protocol

from app.application.dto.queries.user_queries import GetProfileQuery
from app.application.dto.response.user_response import UserResponse


class GetProfileUseCase(Protocol):
    def execute(self, request: GetProfileQuery) -> UserResponse: ...
