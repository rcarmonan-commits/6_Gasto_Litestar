"""Las siete proyecciones analíticas. Solo ADMIN y REVIEWER (guard admin_o_revisor).

Cada reporte tiene sus propios filtros. Con ?formato=csv se descarga como CSV.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from litestar import Controller, Request, Response, get
from litestar.datastructures import State
from litestar.di import NamedDependency
from litestar.params import FromQuery, QueryParameter

from app.application.dto.queries.gasto_queries import (
    DetailReportQuery,
    GastoFilters,
    IvaReportQuery,
    MonthlyReportQuery,
    PlaceReportQuery,
    RoleReportQuery,
    TopReportQuery,
    UserReportQuery,
)
from app.application.dto.response.report_response import ReportResponse
from app.config.container import Container
from app.domain.value_objects.actor import Actor
from app.entrypoints.rest.v1.dto.response.response_dto import ReportResponseDto
from app.entrypoints.rest.v1.mappers.report_rest_mapper import ReportRestMapper
from app.entrypoints.rest.v1.security.guards import admin_o_revisor
from app.entrypoints.rest.v1.swagger.openapi_config import SECURITY

AuthRequest = Request[Actor, str, State]
Formato = Literal["json", "csv"]
FORMATO = QueryParameter(description="json (por defecto) o csv para descargar")


def _responder(reporte: ReportResponse, formato: str) -> Response[ReportResponseDto] | Response[str]:
    if formato == "csv":
        return Response(
            ReportRestMapper.to_csv(reporte),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="reporte-{reporte.nombre}.csv"'},
        )
    return Response(ReportRestMapper.to_dto(reporte))


class ReportController(Controller):
    path = "/api/v1/reportes"
    tags = ["Reportes"]
    guards = [admin_o_revisor]
    security = SECURITY

    @get("/iva", sync_to_thread=True)
    def iva(
        self,
        request: AuthRequest,
        container: NamedDependency[Container],
        desde: FromQuery[date | None] = None,
        hasta: FromQuery[date | None] = None,
        tarifa_iva: Annotated[str | None, QueryParameter(name="tarifaIva", max_length=10)] = None,
        formato: Annotated[Formato, FORMATO] = "json",
    ) -> Response:
        """1. Base, IVA y total por tarifa. Filtros: desde, hasta, tarifaIva."""
        return _responder(
            container.reports.iva(IvaReportQuery(request.user, desde, hasta, tarifa_iva)), formato
        )

    @get("/lugares", sync_to_thread=True)
    def lugares(
        self,
        request: AuthRequest,
        container: NamedDependency[Container],
        lugar: Annotated[str | None, QueryParameter(max_length=120)] = None,
        desde: FromQuery[date | None] = None,
        hasta: FromQuery[date | None] = None,
        formato: Annotated[Formato, FORMATO] = "json",
    ) -> Response:
        """2. Gasto acumulado por lugar. Filtros: lugar, desde, hasta."""
        return _responder(
            container.reports.lugares(PlaceReportQuery(request.user, lugar, desde, hasta)), formato
        )

    @get("/usuarios", sync_to_thread=True)
    def usuarios(
        self,
        request: AuthRequest,
        container: NamedDependency[Container],
        nombre_usuario: Annotated[str | None, QueryParameter(name="nombreUsuario", max_length=40)] = None,
        monto_minimo: Annotated[Decimal | None, QueryParameter(name="montoMinimo")] = None,
        monto_maximo: Annotated[Decimal | None, QueryParameter(name="montoMaximo")] = None,
        formato: Annotated[Formato, FORMATO] = "json",
    ) -> Response:
        """3. Gasto acumulado por cuenta. Filtros: nombreUsuario, montoMinimo, montoMaximo."""
        query = UserReportQuery(request.user, nombre_usuario, monto_minimo, monto_maximo)
        return _responder(container.reports.usuarios(query), formato)

    @get("/mensual", sync_to_thread=True)
    def mensual(
        self,
        request: AuthRequest,
        container: NamedDependency[Container],
        desde: FromQuery[date | None] = None,
        hasta: FromQuery[date | None] = None,
        formato: Annotated[Formato, FORMATO] = "json",
    ) -> Response:
        """4. Evolución mes a mes. Filtros: desde, hasta."""
        return _responder(container.reports.mensual(MonthlyReportQuery(request.user, desde, hasta)), formato)

    @get("/top", sync_to_thread=True)
    def top(
        self,
        request: AuthRequest,
        container: NamedDependency[Container],
        limite: Annotated[int, QueryParameter(ge=1, le=50)] = 5,
        lugar: Annotated[str | None, QueryParameter(max_length=120)] = None,
    ) -> ReportResponseDto:
        """5. Los gastos de mayor valor. Filtros: limite (1 a 50), lugar."""
        return ReportRestMapper.to_dto(container.reports.top(TopReportQuery(request.user, limite, lugar)))

    @get("/detalle", sync_to_thread=True)
    def detalle(
        self,
        request: AuthRequest,
        container: NamedDependency[Container],
        nombre_usuario: Annotated[str | None, QueryParameter(name="nombreUsuario", max_length=40)] = None,
        desde: FromQuery[date | None] = None,
        hasta: FromQuery[date | None] = None,
        lugar: Annotated[str | None, QueryParameter(max_length=120)] = None,
        tarifa_iva: Annotated[str | None, QueryParameter(name="tarifaIva", max_length=10)] = None,
        monto_minimo: Annotated[Decimal | None, QueryParameter(name="montoMinimo")] = None,
        monto_maximo: Annotated[Decimal | None, QueryParameter(name="montoMaximo")] = None,
        texto: Annotated[str | None, QueryParameter(max_length=100)] = None,
        formato: Annotated[Formato, FORMATO] = "json",
    ) -> Response:
        """6. Detalle con todos los criterios combinados."""
        filtros = GastoFilters(
            nombre_usuario=nombre_usuario,
            fecha_desde=desde,
            fecha_hasta=hasta,
            lugar=lugar,
            tarifa_iva=tarifa_iva,
            monto_minimo=monto_minimo,
            monto_maximo=monto_maximo,
            texto=texto,
        )
        return _responder(container.reports.detalle(DetailReportQuery(request.user, filtros)), formato)

    @get("/roles", sync_to_thread=True)
    def roles(self, request: AuthRequest, container: NamedDependency[Container]) -> ReportResponseDto:
        """7. Cantidad de cuentas por rol."""
        return ReportRestMapper.to_dto(container.reports.roles(RoleReportQuery(request.user)))
