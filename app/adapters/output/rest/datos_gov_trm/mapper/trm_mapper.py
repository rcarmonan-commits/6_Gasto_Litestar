"""Traduce la respuesta de la API externa al objeto que entiende el dominio."""

from datetime import date
from decimal import Decimal

from app.adapters.output.rest.datos_gov_trm.dto.response.trm_record_response import (
    TrmRecordResponse,
)
from app.domain.ports.output.infrastructure_ports import ExchangeRate

FUENTE = "Superintendencia Financiera de Colombia vía datos.gov.co"


class TrmMapper:
    @staticmethod
    def to_exchange_rate(record: TrmRecordResponse) -> ExchangeRate:
        return ExchangeRate(
            valor=Decimal(record.valor),
            vigente_desde=date.fromisoformat(record.vigenciadesde[:10]),
            vigente_hasta=date.fromisoformat(record.vigenciahasta[:10]),
            fuente=FUENTE,
        )
