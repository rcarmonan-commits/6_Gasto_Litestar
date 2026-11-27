"""Puerto de entrada: las siete proyecciones analíticas de solo lectura.

Cada reporte recibe su propio juego de filtros: afinar uno no altera a los demás.
"""

from typing import Protocol

from app.application.dto.queries.gasto_queries import (
    DetailReportQuery,
    IvaReportQuery,
    MonthlyReportQuery,
    PlaceReportQuery,
    RoleReportQuery,
    TopReportQuery,
    UserReportQuery,
)
from app.application.dto.response.report_response import ReportResponse


class GetGastoReportsUseCase(Protocol):
    def iva(self, query: IvaReportQuery) -> ReportResponse: ...

    def lugares(self, query: PlaceReportQuery) -> ReportResponse: ...

    def usuarios(self, query: UserReportQuery) -> ReportResponse: ...

    def mensual(self, query: MonthlyReportQuery) -> ReportResponse: ...

    def top(self, query: TopReportQuery) -> ReportResponse: ...

    def detalle(self, query: DetailReportQuery) -> ReportResponse: ...

    def roles(self, query: RoleReportQuery) -> ReportResponse: ...
