"""Eliminación de un gasto, reservada al administrador."""

from app.application.dto.command.gasto_commands import DeleteGastoCommand
from app.application.services.gasto_support import invalidate_gastos_cache
from app.domain.events.domain_events import GastoDeleted
from app.domain.exceptions.gasto_exceptions import GastoNotFoundException
from app.domain.models.gasto import Gasto
from app.domain.ports.output.gasto_persistence_ports import DeleteGastoPort, GetGastoByIdPort
from app.domain.ports.output.infrastructure_ports import CachePort, DomainEventPublisherPort


class DeleteGastoService:
    def __init__(
        self,
        by_id: GetGastoByIdPort,
        deleter: DeleteGastoPort,
        cache: CachePort,
        events: DomainEventPublisherPort,
    ) -> None:
        self._by_id = by_id
        self._deleter = deleter
        self._cache = cache
        self._events = events

    def execute(self, request: DeleteGastoCommand) -> None:
        # El permiso se revisa antes de buscar: a quien no puede borrar no se le
        # confirma siquiera si el gasto existe.
        Gasto.ensure_deletable_by(request.actor)
        gasto = self._by_id.find_by_id(request.gasto_id)
        if gasto is None:
            raise GastoNotFoundException(request.gasto_id)

        self._deleter.delete(request.gasto_id)
        invalidate_gastos_cache(self._cache)
        self._events.publish(
            GastoDeleted(
                gasto_id=request.gasto_id,
                nombre_usuario=gasto.nombre_usuario.value,
                performed_by=request.actor.username,
            )
        )
