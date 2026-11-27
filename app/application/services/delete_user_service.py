"""Un administrador elimina una cuenta.

Tres reglas del caso protegen la operación: nadie se borra a sí mismo, el sistema no
se queda sin administrador y una cuenta con gastos no se borra, porque dejaría
registros contables sin dueño. A esa cuenta se la desactiva.
"""

from app.application.dto.command.user_commands import DeleteUserCommand
from app.domain.events.domain_events import UserDeleted
from app.domain.exceptions.user_exceptions import (
    LastAdminException,
    SelfDeletionException,
    UserHasGastosException,
    UserNotFoundException,
)
from app.domain.ports.output.gasto_persistence_ports import CountGastosByOwnerPort
from app.domain.ports.output.infrastructure_ports import DomainEventPublisherPort
from app.domain.ports.output.user_persistence_ports import (
    CountActiveAdminsPort,
    DeleteUserPort,
    GetUserByIdPort,
)


class DeleteUserService:
    def __init__(
        self,
        by_id: GetUserByIdPort,
        deleter: DeleteUserPort,
        admins: CountActiveAdminsPort,
        gastos: CountGastosByOwnerPort,
        events: DomainEventPublisherPort,
    ) -> None:
        self._by_id = by_id
        self._deleter = deleter
        self._admins = admins
        self._gastos = gastos
        self._events = events

    def execute(self, request: DeleteUserCommand) -> None:
        request.actor.ensure_admin("eliminar cuentas")
        if request.actor.is_self(request.user_id):
            raise SelfDeletionException("No puedes eliminar tu propia cuenta")

        user = self._by_id.find_by_id(request.user_id)
        if user is None:
            raise UserNotFoundException(f"No existe una cuenta con id {request.user_id}")
        if user.is_active_admin and self._admins.count_active_admins() <= 1:
            raise LastAdminException("Es el último administrador activo: no se puede eliminar")

        cantidad = self._gastos.count_by_owner(user.username.value)
        if cantidad:
            raise UserHasGastosException(
                f"La cuenta '{user.username.value}' tiene {cantidad} gasto(s) registrados. "
                "Desactívala en lugar de eliminarla para conservar el registro contable"
            )

        self._deleter.delete(request.user_id)
        self._events.publish(
            UserDeleted(
                user_id=request.user_id,
                username=user.username.value,
                performed_by=request.actor.username,
            )
        )
