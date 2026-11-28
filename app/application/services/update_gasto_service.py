"""Modificación de un gasto: reemplaza sus datos y vuelve a aplicar la regla del IVA."""

from app.application.dto.command.gasto_commands import UpdateGastoCommand
from app.application.dto.response.gasto_response import GastoResponse
from app.application.mappers.gasto_application_mapper import GastoApplicationMapper as Mapper
from app.application.services.gasto_support import GastoOwnerResolver, invalidate_gastos_cache
from app.domain.events.domain_events import GastoUpdated
from app.domain.exceptions.gasto_exceptions import GastoNotFoundException
from app.domain.ports.output.gasto_persistence_ports import GetGastoByIdPort, SaveGastoPort
from app.domain.ports.output.infrastructure_ports import CachePort, DomainEventPublisherPort


class UpdateGastoService:
    def __init__(
        self,
        by_id: GetGastoByIdPort,
        saver: SaveGastoPort,
        owners: GastoOwnerResolver,
        cache: CachePort,
        events: DomainEventPublisherPort,
    ) -> None:
        self._by_id = by_id
        self._saver = saver
        self._owners = owners
        self._cache = cache
        self._events = events

    def execute(self, request: UpdateGastoCommand) -> GastoResponse:
        actor, data = request.actor, request.data
        gasto = self._by_id.find_by_id(request.gasto_id)
        if gasto is None:
            raise GastoNotFoundException(request.gasto_id)

        # Aquí se aplican los permisos del caso: el dominio sabe quién puede tocarlo.
        gasto.ensure_modifiable_by(actor)

        gasto.update(
            fecha=Mapper.to_fecha(data),
            importes=Mapper.to_amounts(data),
            lugar=Mapper.to_lugar(data),
            descripcion=Mapper.to_descripcion(data),
        )
        # Si mandan otro dueño, solo el administrador puede reasignarlo.
        if data.nombre_usuario and data.nombre_usuario.strip().lower() != gasto.nombre_usuario.value:
            gasto.reassign_to(self._owners.resolve(actor, data.nombre_usuario))

        guardado = self._saver.save(gasto)
        invalidate_gastos_cache(self._cache)
        self._events.publish(
            GastoUpdated(
                gasto_id=guardado.id or 0,
                nombre_usuario=guardado.nombre_usuario.value,
                performed_by=actor.username,
            )
        )
        return Mapper.to_response(guardado)
