"""Traduce entre los DTO de la aplicación y el dominio de gastos."""

from app.application.dto.command.gasto_commands import GastoData
from app.application.dto.queries.gasto_queries import GastoFilters
from app.application.dto.response.gasto_response import GastoResponse
from app.application.dto.response.page_response import PageResponse
from app.domain.constants.iva_rate import IvaRate
from app.domain.models.gasto import Gasto, GastoAmounts
from app.domain.models.gasto_search_criteria import GastoSearchCriteria
from app.domain.models.page_result import PageResult
from app.domain.value_objects.gasto_date import GastoDate
from app.domain.value_objects.gasto_description import GastoDescription
from app.domain.value_objects.gasto_place import GastoPlace


class GastoApplicationMapper:
    @staticmethod
    def to_amounts(data: GastoData) -> GastoAmounts:
        tarifa = IvaRate.from_name(data.tarifa_iva) if data.tarifa_iva else None
        return GastoAmounts.settle(
            valor_total_sin_iva=data.valor_total_sin_iva,
            iva_total=data.iva_total,
            valor_total_con_iva=data.valor_total_con_iva,
            tarifa_iva=tarifa,
        )

    @staticmethod
    def to_fecha(data: GastoData) -> GastoDate:
        return GastoDate.of(data.fecha)

    @staticmethod
    def to_lugar(data: GastoData) -> GastoPlace:
        return GastoPlace.of(data.lugar)

    @staticmethod
    def to_descripcion(data: GastoData) -> GastoDescription:
        return GastoDescription.of(data.descripcion)

    @staticmethod
    def to_criteria(filters: GastoFilters) -> GastoSearchCriteria:
        texto = (filters.texto or "").strip() or None
        lugar = (filters.lugar or "").strip() or None
        usuario = (filters.nombre_usuario or "").strip().lower() or None
        return GastoSearchCriteria(
            nombre_usuario=usuario,
            fecha_desde=filters.fecha_desde,
            fecha_hasta=filters.fecha_hasta,
            lugar=lugar,
            tarifa_iva=IvaRate.from_name(filters.tarifa_iva) if filters.tarifa_iva else None,
            monto_minimo=filters.monto_minimo,
            monto_maximo=filters.monto_maximo,
            texto=texto,
        )

    @staticmethod
    def to_response(gasto: Gasto) -> GastoResponse:
        return GastoResponse(
            id=gasto.id or 0,
            fecha=gasto.fecha.value,
            valor_total_sin_iva=gasto.valor_total_sin_iva,
            iva_total=gasto.iva_total,
            valor_total_con_iva=gasto.valor_total_con_iva,
            nombre_usuario=gasto.nombre_usuario.value,
            lugar=gasto.lugar.value,
            descripcion=gasto.descripcion.value,
            tarifa_iva=gasto.tarifa_iva.value if gasto.tarifa_iva else None,
            tarifa_efectiva=gasto.tarifa_efectiva,
            created_at=gasto.created_at,
            updated_at=gasto.updated_at,
        )

    @classmethod
    def to_page(cls, page: PageResult[Gasto]) -> PageResponse[GastoResponse]:
        return PageResponse(
            items=[cls.to_response(gasto) for gasto in page.items],
            total=page.total,
            page=page.page,
            size=page.size,
            pages=page.pages,
        )
