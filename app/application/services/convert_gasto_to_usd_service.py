"""Un gasto en dólares, a la TRM vigente el día en que se hizo.

Consume un servicio externo (la TRM que publica datos.gov.co) a través de su puerto.
Si el servicio no responde, la respuesta lo dice y el resto de la API sigue
funcionando: una dependencia externa caída no tumba el registro de gastos.
"""

from datetime import date, timedelta

from app.application.dto.queries.gasto_queries import ConvertGastoToUsdQuery
from app.application.dto.response.gasto_response import GastoConversionResponse
from app.common.helpers.money import to_money
from app.domain.exceptions.gasto_exceptions import GastoNotFoundException
from app.domain.ports.output.gasto_persistence_ports import GetGastoByIdPort
from app.domain.ports.output.infrastructure_ports import CachePort, ExchangeRate, ExchangeRatePort

FUENTE_TRM = "Superintendencia Financiera de Colombia vía datos.gov.co"
_TTL_TRM = timedelta(hours=12)  # la TRM de un día pasado no cambia


class ConvertGastoToUsdService:
    def __init__(self, by_id: GetGastoByIdPort, rates: ExchangeRatePort, cache: CachePort) -> None:
        self._by_id = by_id
        self._rates = rates
        self._cache = cache

    def execute(self, request: ConvertGastoToUsdQuery) -> GastoConversionResponse:
        gasto = self._by_id.find_by_id(request.gasto_id)
        if gasto is None:
            raise GastoNotFoundException(request.gasto_id)
        gasto.ensure_readable_by(request.actor)

        trm = self._trm(gasto.fecha.value)
        if trm is None:
            return GastoConversionResponse(
                gasto_id=gasto.id or 0,
                fecha=gasto.fecha.value,
                valor_total_con_iva=gasto.valor_total_con_iva,
                trm_disponible=False,
                trm=None,
                vigencia_desde=None,
                vigencia_hasta=None,
                valor_en_usd=None,
                fuente=FUENTE_TRM,
                mensaje="El servicio de la TRM no respondió. Intenta de nuevo en unos minutos",
            )
        return GastoConversionResponse(
            gasto_id=gasto.id or 0,
            fecha=gasto.fecha.value,
            valor_total_con_iva=gasto.valor_total_con_iva,
            trm_disponible=True,
            trm=trm.valor,
            vigencia_desde=trm.vigente_desde,
            vigencia_hasta=trm.vigente_hasta,
            valor_en_usd=to_money(gasto.valor_total_con_iva / trm.valor),
            fuente=trm.fuente,
            mensaje="Conversión a la TRM vigente en la fecha del gasto",
        )

    def _trm(self, dia: date) -> ExchangeRate | None:
        clave = f"trm:{dia.isoformat()}"
        try:
            # Solo se guarda en caché una respuesta buena; un fallo se reintenta.
            return self._cache.get_or_compute(clave, _TTL_TRM, lambda: self._fetch_or_raise(dia))
        except _TrmUnavailable:
            return None

    def _fetch_or_raise(self, dia: date) -> ExchangeRate:
        trm = self._rates.trm_for(dia)
        if trm is None:
            raise _TrmUnavailable
        return trm


class _TrmUnavailable(Exception):
    pass
