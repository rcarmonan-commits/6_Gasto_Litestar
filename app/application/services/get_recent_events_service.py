"""Últimos eventos de dominio que pasaron por la cola, para auditoría del administrador."""

from app.application.dto.queries.user_queries import GetRecentEventsQuery
from app.application.dto.response.user_response import EventResponse
from app.application.mappers.user_application_mapper import UserApplicationMapper
from app.domain.exceptions.domain_exception import InvalidValueException
from app.domain.ports.output.infrastructure_ports import DomainEventPublisherPort


class GetRecentEventsService:
    def __init__(self, events: DomainEventPublisherPort) -> None:
        self._events = events

    def execute(self, request: GetRecentEventsQuery) -> list[EventResponse]:
        request.actor.ensure_admin("consultar la bitácora de eventos")
        if not 1 <= request.limit <= 200:
            raise InvalidValueException("limit debe estar entre 1 y 200")
        return [UserApplicationMapper.to_event_response(e) for e in self._events.recent(request.limit)]
