"""Traduce gastos entre el dominio, los DTO de persistencia y la tabla."""

from app.adapters.output.persistence.sql.mysql.dto.request.persistence_requests import (
    GastoPersistenceRequest,
)
from app.adapters.output.persistence.sql.mysql.dto.response.persistence_responses import (
    GastoPersistenceResponse,
)
from app.adapters.output.persistence.sql.mysql.entities.gasto_entity import GastoEntity
from app.adapters.output.persistence.sql.mysql.mapper.user_persistence_mapper import as_utc
from app.common.helpers.money import to_money
from app.domain.constants.iva_rate import IvaRate
from app.domain.models.gasto import Gasto, GastoAmounts
from app.domain.value_objects.gasto_amount import GastoAmount
from app.domain.value_objects.gasto_date import GastoDate
from app.domain.value_objects.gasto_description import GastoDescription
from app.domain.value_objects.gasto_place import GastoPlace
from app.domain.value_objects.username import Username


class GastoPersistenceMapper:
    @staticmethod
    def to_request(gasto: Gasto) -> GastoPersistenceRequest:
        return GastoPersistenceRequest(
            id=gasto.id,
            fecha=gasto.fecha.value,
            valor_total_sin_iva=gasto.valor_total_sin_iva,
            iva_total=gasto.iva_total,
            valor_total_con_iva=gasto.valor_total_con_iva,
            tarifa_iva=gasto.tarifa_iva.value if gasto.tarifa_iva else None,
            nombre_usuario=gasto.nombre_usuario.value,
            lugar=gasto.lugar.value,
            descripcion=gasto.descripcion.value,
        )

    @staticmethod
    def apply(request: GastoPersistenceRequest, entity: GastoEntity) -> None:
        entity.fecha = request.fecha
        entity.valor_total_sin_iva = request.valor_total_sin_iva
        entity.iva_total = request.iva_total
        entity.valor_total_con_iva = request.valor_total_con_iva
        entity.tarifa_iva = request.tarifa_iva
        entity.nombre_usuario = request.nombre_usuario
        entity.lugar = request.lugar
        entity.descripcion = request.descripcion

    @staticmethod
    def to_response(entity: GastoEntity) -> GastoPersistenceResponse:
        return GastoPersistenceResponse(
            id=entity.id,
            fecha=entity.fecha,
            valor_total_sin_iva=entity.valor_total_sin_iva,
            iva_total=entity.iva_total,
            valor_total_con_iva=entity.valor_total_con_iva,
            tarifa_iva=entity.tarifa_iva,
            nombre_usuario=entity.nombre_usuario,
            lugar=entity.lugar,
            descripcion=entity.descripcion,
            creado_en=entity.creado_en,
            actualizado_en=entity.actualizado_en,
        )

    @staticmethod
    def to_domain(row: GastoPersistenceResponse) -> Gasto:
        # to_money normaliza lo que devuelva el motor (SQLite entrega flotantes).
        importes = GastoAmounts(
            sin_iva=GastoAmount(to_money(row.valor_total_sin_iva)),
            iva=GastoAmount(to_money(row.iva_total)),
            con_iva=GastoAmount(to_money(row.valor_total_con_iva)),
            tarifa=IvaRate(row.tarifa_iva) if row.tarifa_iva else None,
        )
        return Gasto(
            id=row.id,
            fecha=GastoDate.reconstitute(row.fecha),
            importes=importes,
            nombre_usuario=Username(row.nombre_usuario),
            lugar=GastoPlace(row.lugar),
            descripcion=GastoDescription(row.descripcion),
            created_at=as_utc(row.creado_en),
            updated_at=as_utc(row.actualizado_en),
        )
