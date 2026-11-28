"""Puerto de entrada: últimos eventos de dominio publicados en la cola."""

from typing import Protocol

from app.application.dto.queries.user_queries import GetRecentEventsQuery
from app.application.dto.response.user_response import EventResponse


class GetRecentEventsUseCase(Protocol):
    def execute(self, request: GetRecentEventsQuery) -> list[EventResponse]: ...
