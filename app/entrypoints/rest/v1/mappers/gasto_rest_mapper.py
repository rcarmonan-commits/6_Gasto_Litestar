"""Traduce entre los DTO HTTP de gastos y los de la capa de aplicación."""

from app.application.dto.command.gasto_commands import GastoData
from app.application.dto.response.gasto_response import (
    CatalogItemResponse,
    CatalogsResponse,
    GastoConversionResponse,
    GastoResponse,
)
from app.application.dto.response.page_response import PageResponse
from app.entrypoints.rest.v1.dto.request.gasto_request_dto import GastoRequestDto
from app.entrypoints.rest.v1.dto.response.response_dto import (
    CatalogItemDto,
    CatalogsResponseDto,
    GastoConversionResponseDto,
    GastoPageDto,
    GastoResponseDto,
)


class GastoRestMapper:
    @staticmethod
    def to_data(dto: GastoRequestDto) -> GastoData:
        return GastoData(
            fecha=dto.fecha,
            valor_total_sin_iva=dto.valorTotalSinIVA,
            iva_total=dto.ivaTotal,
            valor_total_con_iva=dto.valorTotalConIVA,
            tarifa_iva=dto.tarifaIva,
            nombre_usuario=dto.nombreUsuario,
            lugar=dto.lugar,
            descripcion=dto.descripcion,
        )

    @staticmethod
    def to_dto(gasto: GastoResponse) -> GastoResponseDto:
        return GastoResponseDto(
            id=gasto.id,
            fecha=gasto.fecha,
            valorTotalSinIVA=gasto.valor_total_sin_iva,
            ivaTotal=gasto.iva_total,
            valorTotalConIVA=gasto.valor_total_con_iva,
            nombreUsuario=gasto.nombre_usuario,
            lugar=gasto.lugar,
            descripcion=gasto.descripcion,
            tarifaIva=gasto.tarifa_iva,
            tarifaEfectiva=gasto.tarifa_efectiva,
            creadoEn=gasto.created_at,
            actualizadoEn=gasto.updated_at,
        )

    @classmethod
    def to_page_dto(cls, page: PageResponse[GastoResponse]) -> GastoPageDto:
        return GastoPageDto(
            items=[cls.to_dto(g) for g in page.items],
            total=page.total,
            page=page.page,
            size=page.size,
            pages=page.pages,
        )

    @staticmethod
    def to_conversion_dto(c: GastoConversionResponse) -> GastoConversionResponseDto:
        return GastoConversionResponseDto(
            gastoId=c.gasto_id,
            fecha=c.fecha,
            valorTotalConIVA=c.valor_total_con_iva,
            trmDisponible=c.trm_disponible,
            trm=c.trm,
            vigenciaDesde=c.vigencia_desde,
            vigenciaHasta=c.vigencia_hasta,
            valorEnUSD=c.valor_en_usd,
            fuente=c.fuente,
            mensaje=c.mensaje,
        )

    @staticmethod
    def to_catalogs_dto(c: CatalogsResponse) -> CatalogsResponseDto:
        def item(i: CatalogItemResponse) -> CatalogItemDto:
            return CatalogItemDto(codigo=i.codigo, descripcion=i.descripcion, porcentaje=i.porcentaje)

        return CatalogsResponseDto(
            tarifasIva=[item(i) for i in c.tarifas_iva],
            roles=[item(i) for i in c.roles],
            estados=[item(i) for i in c.estados],
        )
