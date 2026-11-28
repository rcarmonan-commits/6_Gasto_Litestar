"""Registro de un gasto.

El servicio orquesta y no decide reglas: verifica el permiso, le pide al dominio que
construya el gasto (ahí vive la regla del IVA), lo guarda por el puerto de salida,
invalida la caché y publica el evento.
"""

from app.application.dto.command.gasto_commands import CreateGastoCommand
from app.application.dto.response.gasto_response import GastoResponse
from app.application.mappers.gasto_application_mapper import GastoApplicationMapper as Mapper
from app.application.services.gasto_support import GastoOwnerResolver, invalidate_gastos_cache
from app.domain.events.domain_events import GastoCreated
from app.domain.models.gasto import Gasto
from app.domain.ports.output.gasto_persistence_ports import SaveGastoPort
from app.domain.ports.output.infrastructure_ports import CachePort, DomainEventPublisherPort


class CreateGastoService:
    def __init__(
        self,
        saver: SaveGastoPort,
        owners: GastoOwnerResolver,
        cache: CachePort,
        events: DomainEventPublisherPort,
    ) -> None:
        self._saver = saver
        self._owners = owners
        self._cache = cache
        self._events = events

    def execute(self, request: CreateGastoCommand) -> GastoResponse:
        actor, data = request.actor, request.data
        actor.ensure_can_write_gastos()

        gasto = Gasto.register(
            fecha=Mapper.to_fecha(data),
            importes=Mapper.to_amounts(data),
            nombre_usuario=self._owners.resolve(actor, data.nombre_usuario),
            lugar=Mapper.to_lugar(data),
            descripcion=Mapper.to_descripcion(data),
        )
        guardado = self._saver.save(gasto)

        invalidate_gastos_cache(self._cache)
        self._events.publish(
            GastoCreated(
                gasto_id=guardado.id or 0,
                nombre_usuario=guardado.nombre_usuario.value,
                valor_total_con_iva=str(guardado.valor_total_con_iva),
                performed_by=actor.username,
            )
        )
        return Mapper.to_response(guardado)
