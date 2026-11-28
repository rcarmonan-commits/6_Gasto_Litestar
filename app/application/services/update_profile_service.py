"""Una persona actualiza su propia cuenta.

Para cambiar la contraseña pide la actual: si alguien encuentra la sesión abierta en
otro equipo, no puede quedarse con la cuenta.
"""

from app.application.dto.command.user_commands import UpdateProfileCommand
from app.application.dto.response.user_response import UserResponse
from app.application.mappers.user_application_mapper import UserApplicationMapper
from app.application.services.user_account_support import UserAccountSupport
from app.domain.events.domain_events import UserUpdated
from app.domain.exceptions.domain_exception import InvalidValueException
from app.domain.exceptions.user_exceptions import UserNotFoundException
from app.domain.ports.output.infrastructure_ports import DomainEventPublisherPort
from app.domain.ports.output.user_persistence_ports import GetUserByIdPort, SaveUserPort
from app.domain.value_objects.email_address import EmailAddress
from app.domain.value_objects.person_name import PersonName


class UpdateProfileService:
    def __init__(
        self,
        support: UserAccountSupport,
        by_id: GetUserByIdPort,
        saver: SaveUserPort,
        events: DomainEventPublisherPort,
    ) -> None:
        self._support = support
        self._by_id = by_id
        self._saver = saver
        self._events = events

    def execute(self, request: UpdateProfileCommand) -> UserResponse:
        user = self._by_id.find_by_id(request.actor.user_id)
        if user is None:
            raise UserNotFoundException("Tu cuenta ya no existe")

        cambios: dict[str, object] = {}
        if request.name is not None:
            cambios["name"] = PersonName.of(request.name)
        if request.email is not None:
            correo = EmailAddress.of(request.email)
            self._support.ensure_email_available(correo, owner_id=user.id)
            cambios["email"] = correo
        if request.new_password is not None:
            if not request.current_password or not self._support.password_matches(
                request.current_password, user.password_hash
            ):
                raise InvalidValueException("La contraseña actual no coincide")
            cambios["password_hash"] = self._support.hash_password(request.new_password)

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
