"""Puerto de entrada: consulta una cuenta por su id."""

from typing import Protocol

from app.application.dto.queries.user_queries import GetUserByIdQuery
from app.application.dto.response.user_response import UserResponse


class GetUserByIdUseCase(Protocol):
    def execute(self, request: GetUserByIdQuery) -> UserResponse: ...
