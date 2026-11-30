"""Rutas de apoyo: catálogos, bitácora de eventos, salud del servicio y raíz."""

import time
from datetime import datetime
from typing import Annotated

from litestar import Controller, Request, get
from litestar.datastructures import State
from litestar.di import NamedDependency
from litestar.params import QueryParameter
from litestar.response import Redirect
from sqlalchemy import text

from app.application.dto.queries.user_queries import GetRecentEventsQuery
from app.common.helpers.clock import now_utc
from app.config.container import Container
from app.domain.value_objects.actor import Actor
from app.entrypoints.rest.v1.dto.response.response_dto import (
    CatalogsResponseDto,
    EventResponseDto,
    HealthResponseDto,
)
from app.entrypoints.rest.v1.mappers.gasto_rest_mapper import GastoRestMapper
from app.entrypoints.rest.v1.mappers.user_rest_mapper import UserRestMapper
from app.entrypoints.rest.v1.security.guards import solo_admin
from app.entrypoints.rest.v1.swagger.openapi_config import SECURITY

PUBLICA = {"exclude_from_auth": True}
_INICIO_MONO = time.monotonic()
_INICIO: datetime = now_utc()


class CatalogController(Controller):
    path = "/api/v1/catalogos"
    tags = ["Catálogos"]

    @get("/", opt=PUBLICA, sync_to_thread=False)
    def catalogs(self, container: NamedDependency[Container]) -> CatalogsResponseDto:
        """Tarifas de IVA, roles y estados válidos. Público."""
        return GastoRestMapper.to_catalogs_dto(container.catalogs.execute())


class EventController(Controller):
    path = "/api/v1/eventos"
    tags = ["Auditoría"]
    guards = [solo_admin]
    security = SECURITY

    @get("/", sync_to_thread=False)
    def recent_events(
        self,
        request: Request[Actor, str, State],
        container: NamedDependency[Container],
        limit: Annotated[int, QueryParameter(ge=1, le=200)] = 50,
    ) -> list[EventResponseDto]:
        """Últimos eventos de dominio publicados en la cola (crear, modificar, eliminar)."""
        eventos = container.recent_events.execute(GetRecentEventsQuery(request.user, limit))
        return [UserRestMapper.to_event_dto(e) for e in eventos]


class HealthController(Controller):
    path = "/"
    tags = ["Salud"]

    @get("/health", opt=PUBLICA, sync_to_thread=True)
    def health(self, container: NamedDependency[Container]) -> HealthResponseDto:
        """Estado del servicio y de la conexión a la base. Público, para el monitor de Render."""
        try:
            with container.engine.connect() as conexion:
                conexion.execute(text("SELECT 1"))
            base = "UP"
        except Exception:
            base = "DOWN"
        return HealthResponseDto(
            estado="UP" if base == "UP" else "DEGRADED",
            servicio=container.settings.app_name,
            version=container.settings.version,
            entorno=container.settings.env,
            baseDeDatos=base,
            motor=container.engine.dialect.name,
            activoDesde=_INICIO,
            segundosActivo=int(time.monotonic() - _INICIO_MONO),
        )

    @get("/", opt=PUBLICA, include_in_schema=False, sync_to_thread=False)
    def root(self) -> Redirect:
        return Redirect(path="/docs")
