"""Traduce cuentas del dominio a respuestas de la aplicación."""

from app.application.dto.response.page_response import PageResponse
from app.application.dto.response.user_response import EventResponse, UserResponse
from app.domain.events.domain_events import DomainEvent
from app.domain.models.page_result import PageResult
from app.domain.models.user import User


class UserApplicationMapper:
    @staticmethod
    def to_response(user: User) -> UserResponse:
        # Aquí se decide qué sale de la cuenta. El hash se queda adentro.
        return UserResponse(
            id=user.id or 0,
            username=user.username.value,
            name=user.name.value,
            email=user.email.value,
            role=user.role.value,
            status=user.status.value,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    @classmethod
    def to_page(cls, page: PageResult[User]) -> PageResponse[UserResponse]:
        return PageResponse(
            items=[cls.to_response(user) for user in page.items],
            total=page.total,
            page=page.page,
            size=page.size,
            pages=page.pages,
        )

    @staticmethod
    def to_event_response(event: DomainEvent) -> EventResponse:
        return EventResponse(
            name=event.name,
            occurred_at=event.occurred_at,
            performed_by=event.performed_by,
            payload=event.payload(),
        )
