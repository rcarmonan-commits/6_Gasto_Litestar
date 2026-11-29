"""Adaptador REST hacia la API pública de la TRM.

Implementa ExchangeRatePort. Degrada con elegancia: ante cualquier fallo (tiempo
agotado, respuesta rara, servicio caído) devuelve None, y el caso de uso informa que la
TRM no está disponible en lugar de romper la petición.
"""

import json
import logging
from datetime import date
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from app.adapters.output.rest.datos_gov_trm.config.trm_config import TrmConfig
from app.adapters.output.rest.datos_gov_trm.dto.request.trm_query_request import TrmQueryRequest
from app.adapters.output.rest.datos_gov_trm.dto.response.trm_record_response import (
    TrmRecordResponse,
)
from app.adapters.output.rest.datos_gov_trm.mapper.trm_mapper import TrmMapper
from app.common.helpers.safe_url import NoRedirectHandler, ensure_public_https
from app.domain.ports.output.infrastructure_ports import ExchangeRate

log = logging.getLogger(__name__)


class TrmRestAdapter:
    def __init__(self, config: TrmConfig) -> None:
        self._config = config
        self._opener = build_opener(NoRedirectHandler)

    def trm_for(self, day: date) -> ExchangeRate | None:
        if not self._config.enabled:
            return None
        try:
            ensure_public_https(self._config.url)
            consulta = TrmQueryRequest(dia=day)
            url = f"{self._config.url}?{urlencode(consulta.to_params())}"
            peticion = Request(url, headers={"Accept": "application/json", "User-Agent": "gastos-litestar"})
            with self._opener.open(peticion, timeout=self._config.timeout_seconds) as respuesta:
                datos = json.loads(respuesta.read(64_000))  # una respuesta de 1 registro es pequeña
            if not isinstance(datos, list) or not datos:
                return None
            return TrmMapper.to_exchange_rate(TrmRecordResponse.from_json(datos[0]))
        except Exception:
            log.warning("No se pudo consultar la TRM del %s", day, exc_info=True)
            return None
