"""CRUD de la entidad del Ejercicio 6: Gasto.

Recorrido de una operación, por ejemplo POST /api/v1/gastos:
  1. JwtAuthMiddleware valida el token y deja el actor en request.user.
  2. El guard puede_escribir_gastos revisa el rol (ADMIN o MEMBER).
  3. Este controlador traduce el JSON a un CreateGastoCommand.
  4. CreateGastoService (caso de uso) le pide al dominio construir el Gasto: ahí se
     aplica la regla del IVA.
  5. GastoPersistenceAdapter (puerto de salida) lo guarda en MySQL.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated

from litestar import Controller, Request, delete, get, post, put
from litestar.datastructures import State
from litestar.di import NamedDependency
from litestar.params import FromPath, JSONBody, QueryParameter

from app.application.dto.command.gasto_commands import (
    CreateGastoCommand,
    DeleteGastoCommand,
    UpdateGastoCommand,
)
from app.application.dto.queries.gasto_queries import (
    ConvertGastoToUsdQuery,
    GastoFilters,
    GetAllGastosQuery,
    GetGastoByIdQuery,
)
from app.config.container import Container
from app.domain.value_objects.actor import Actor
from app.entrypoints.rest.v1.dto.request.gasto_request_dto import GastoRequestDto
from app.entrypoints.rest.v1.dto.response.response_dto import (
    GastoConversionResponseDto,
    GastoPageDto,
    GastoResponseDto,
)
from app.entrypoints.rest.v1.mappers.gasto_rest_mapper import GastoRestMapper
from app.entrypoints.rest.v1.security.guards import puede_escribir_gastos, solo_admin
from app.entrypoints.rest.v1.swagger.openapi_config import SECURITY

AuthRequest = Request[Actor, str, State]


class GastoController(Controller):
    path = "/api/v1/gastos"
    tags = ["Gastos"]
    security = SECURITY

    @get("/", sync_to_thread=True)
    def list_gastos(
        self,
        request: AuthRequest,
        container: NamedDependency[Container],
        nombre_usuario: Annotated[str | None, QueryParameter(name="nombreUsuario", max_length=40)] = None,
        fecha_desde: Annotated[date | None, QueryParameter(name="fechaDesde")] = None,
        fecha_hasta: Annotated[date | None, QueryParameter(name="fechaHasta")] = None,
        lugar: Annotated[str | None, QueryParameter(max_length=120)] = None,
        tarifa_iva: Annotated[str | None, QueryParameter(name="tarifaIva", max_length=10)] = None,
        monto_minimo: Annotated[Decimal | None, QueryParameter(name="montoMinimo")] = None,
        monto_maximo: Annotated[Decimal | None, QueryParameter(name="montoMaximo")] = None,
        texto: Annotated[str | None, QueryParameter(max_length=100)] = None,
        page: Annotated[int, QueryParameter(ge=1)] = 1,
        size: Annotated[int, QueryParameter(ge=1, le=100)] = 20,
    ) -> GastoPageDto:
        """Listado paginado con ocho filtros opcionales y combinables.

        Un MEMBER solo ve sus propios gastos; ADMIN y REVIEWER ven todos.
        """
        filtros = GastoFilters(
            nombre_usuario=nombre_usuario,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            lugar=lugar,
            tarifa_iva=tarifa_iva,
            monto_minimo=monto_minimo,
            monto_maximo=monto_maximo,
            texto=texto,
        )
        pagina = container.get_all_gastos.execute(GetAllGastosQuery(request.user, filtros, page, size))
        return GastoRestMapper.to_page_dto(pagina)

    @post("/", guards=[puede_escribir_gastos], sync_to_thread=True)
    def create_gasto(
        self, request: AuthRequest, data: JSONBody[GastoRequestDto], container: NamedDependency[Container]
    ) -> GastoResponseDto:
        """Registra un gasto.

        Con tarifaIva el sistema liquida el IVA; sin ella, los tres importes deben cuadrar.
        """
        comando = CreateGastoCommand(actor=request.user, data=GastoRestMapper.to_data(data))
        return GastoRestMapper.to_dto(container.create_gasto.execute(comando))

    @get("/{gasto_id:int}", sync_to_thread=True)
    def get_gasto(
        self, request: AuthRequest, gasto_id: FromPath[int], container: NamedDependency[Container]
    ) -> GastoResponseDto:
        """Consulta un gasto. Un MEMBER recibe 403 si el gasto es de otra cuenta."""
        return GastoRestMapper.to_dto(
            container.get_gasto_by_id.execute(GetGastoByIdQuery(request.user, gasto_id))
        )

    @put("/{gasto_id:int}", guards=[puede_escribir_gastos], sync_to_thread=True)
    def update_gasto(
        self,
        request: AuthRequest,
        gasto_id: FromPath[int],
        data: JSONBody[GastoRequestDto],
        container: NamedDependency[Container],
    ) -> GastoResponseDto:
        """Reemplaza los datos de un gasto.

        Un MEMBER solo modifica los suyos; reasignar el dueño es de ADMIN.
        """
        comando = UpdateGastoCommand(
            actor=request.user, gasto_id=gasto_id, data=GastoRestMapper.to_data(data)
        )
        return GastoRestMapper.to_dto(container.update_gasto.execute(comando))

    @delete("/{gasto_id:int}", guards=[solo_admin], sync_to_thread=True)
    def delete_gasto(
        self, request: AuthRequest, gasto_id: FromPath[int], container: NamedDependency[Container]
    ) -> None:
        """Elimina un gasto. Solo ADMIN: un MEMBER o un REVIEWER reciben 403."""
        container.delete_gasto.execute(DeleteGastoCommand(request.user, gasto_id))

    @get("/{gasto_id:int}/usd", sync_to_thread=True)
    def gasto_in_usd(
        self, request: AuthRequest, gasto_id: FromPath[int], container: NamedDependency[Container]
    ) -> GastoConversionResponseDto:
        """El gasto en dólares a la TRM del día en que se hizo (servicio externo de datos.gov.co)."""
        conversion = container.convert_gasto.execute(ConvertGastoToUsdQuery(request.user, gasto_id))
        return GastoRestMapper.to_conversion_dto(conversion)
