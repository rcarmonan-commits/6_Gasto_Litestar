"""Alta de cuentas por un administrador."""

from app.application.dto.command.user_commands import CreateUserCommand
from app.application.dto.response.user_response import UserResponse
from app.application.mappers.user_application_mapper import UserApplicationMapper
from app.application.services.user_account_support import UserAccountSupport
from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.events.domain_events import UserCreated
from app.domain.ports.output.infrastructure_ports import DomainEventPublisherPort
from app.domain.ports.output.user_persistence_ports import SaveUserPort


class CreateUserService:
    def __init__(
        self,
        support: UserAccountSupport,
        saver: SaveUserPort,
        events: DomainEventPublisherPort,
    ) -> None:
        self._support = support
        self._saver = saver
        self._events = events

    def execute(self, request: CreateUserCommand) -> UserResponse:
        # Segunda línea de defensa: la ruta ya tiene un guard de ADMIN, pero el caso de
        # uso no confía en que siempre lo llamen desde esa ruta.
        request.actor.ensure_admin("crear cuentas")
        nuevo = self._support.build_new_user(
            username=request.username,
            name=request.name,
            email=request.email,
            password=request.password,
            role=UserRole.from_name(request.role),
            status=UserStatus.from_name(request.status),
        )
        guardado = self._saver.save(nuevo)
        self._events.publish(
            UserCreated(
                user_id=guardado.id or 0,
                username=guardado.username.value,
                email=guardado.email.value,
                name=guardado.name.value,
                role=guardado.role.value,
                performed_by=request.actor.username,
            )
        )
        return UserApplicationMapper.to_response(guardado)
