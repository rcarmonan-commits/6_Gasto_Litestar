"""Puerto de entrada: lista paginada de cuentas."""

from typing import Protocol

from app.application.dto.queries.user_queries import GetAllUsersQuery
from app.application.dto.response.page_response import PageResponse


class GetAllUsersUseCase(Protocol):
    def execute(self, request: GetAllUsersQuery) -> PageResponse: ...
