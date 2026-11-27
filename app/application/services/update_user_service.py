"""Un administrador modifica una cuenta. Solo cambia lo que llega; lo demás queda igual."""

from app.application.dto.command.user_commands import UpdateUserCommand
from app.application.dto.response.user_response import UserResponse
from app.application.mappers.user_application_mapper import UserApplicationMapper
from app.application.services.user_account_support import UserAccountSupport
from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.events.domain_events import UserUpdated
from app.domain.exceptions.domain_exception import ConflictException
from app.domain.exceptions.user_exceptions import LastAdminException, UserNotFoundException
from app.domain.ports.output.infrastructure_ports import DomainEventPublisherPort
from app.domain.ports.output.user_persistence_ports import (
    CountActiveAdminsPort,
    GetUserByIdPort,
    SaveUserPort,
)
from app.domain.value_objects.email_address import EmailAddress
from app.domain.value_objects.person_name import PersonName


class UpdateUserService:
    def __init__(
        self,
        support: UserAccountSupport,
        by_id: GetUserByIdPort,
        saver: SaveUserPort,
        admins: CountActiveAdminsPort,
        events: DomainEventPublisherPort,
    ) -> None:
        self._support = support
        self._by_id = by_id
        self._saver = saver
        self._admins = admins
        self._events = events

    def execute(self, request: UpdateUserCommand) -> UserResponse:
        request.actor.ensure_admin("modificar cuentas")
        user = self._by_id.find_by_id(request.user_id)
        if user is None:
            raise UserNotFoundException(f"No existe una cuenta con id {request.user_id}")

        cambios: dict[str, object] = {}
        if request.name is not None:
            cambios["name"] = PersonName.of(request.name)
        if request.email is not None:
            correo = EmailAddress.of(request.email)
            self._support.ensure_email_available(correo, owner_id=user.id)
            cambios["email"] = correo
        if request.password is not None:
            cambios["password_hash"] = self._support.hash_password(request.password)

        nuevo_rol = UserRole.from_name(request.role) if request.role is not None else user.role
        nuevo_estado = UserStatus.from_name(request.status) if request.status is not None else user.status
        if (nuevo_rol, nuevo_estado) != (user.role, user.status):
            # Cambiarse el propio rol o desactivarse a uno mismo es la forma clásica de
            # dejar el sistema sin administrador por accidente.
            if request.actor.is_self(request.user_id):
                raise ConflictException("No puedes cambiar tu propio rol ni tu propio estado")
            deja_de_ser_admin_activo = user.is_active_admin and not (
                nuevo_rol is UserRole.ADMIN and nuevo_estado is UserStatus.ACTIVE
            )
            if deja_de_ser_admin_activo and self._admins.count_active_admins() <= 1:
                raise LastAdminException("Es el último administrador activo: no puede perder ese rol")
            cambios["role"] = nuevo_rol
            cambios["status"] = nuevo_estado

        if not cambios:
            return UserApplicationMapper.to_response(user)

        guardado = self._saver.save(user.with_changes(**cambios))
        self._events.publish(
            UserUpdated(
                user_id=guardado.id or 0,
                username=guardado.username.value,
                performed_by=request.actor.username,
            )
        )
        return UserApplicationMapper.to_response(guardado)
