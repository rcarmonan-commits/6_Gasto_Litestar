"""Adaptadores técnicos: caché, cola de eventos, TRM y defensa SSRF."""

import time
from datetime import date, timedelta

import pytest

from app.adapters.output.cache.in_memory_cache_adapter import InMemoryCacheAdapter
from app.adapters.output.queue.in_memory_event_publisher_adapter import (
    InMemoryEventPublisherAdapter,
)
from app.adapters.output.rest.datos_gov_trm.adapter.trm_rest_adapter import TrmRestAdapter
from app.adapters.output.rest.datos_gov_trm.config.trm_config import TrmConfig
from app.adapters.output.rest.datos_gov_trm.dto.request.trm_query_request import TrmQueryRequest
from app.adapters.output.rest.datos_gov_trm.dto.response.trm_record_response import (
    TrmRecordResponse,
)
from app.adapters.output.rest.datos_gov_trm.mapper.trm_mapper import TrmMapper
from app.common.helpers.safe_url import UnsafeUrlError, ensure_public_https
from app.domain.events.domain_events import GastoCreated, UserCreated
from app.entrypoints.rest.v1.mappers.report_rest_mapper import csv_safe


def test_cache_calcula_una_vez_y_expira():
    cache = InMemoryCacheAdapter()
    llamadas = []

    def calcular():
        llamadas.append(1)
        return 42

    assert cache.get_or_compute("k", timedelta(seconds=60), calcular) == 42
    assert cache.get_or_compute("k", timedelta(seconds=60), calcular) == 42
    assert len(llamadas) == 1
    cache.get_or_compute("corta", timedelta(milliseconds=1), calcular)
    time.sleep(0.01)
    cache.get_or_compute("corta", timedelta(milliseconds=1), calcular)
    assert len(llamadas) == 3


def test_cache_invalida_por_prefijo():
    cache = InMemoryCacheAdapter()
    cache.get_or_compute("gastos:todos", timedelta(seconds=60), lambda: 1)
    cache.get_or_compute("trm:2026-01-01", timedelta(seconds=60), lambda: 2)
    cache.evict_prefix("gastos:")
    assert cache.get_or_compute("gastos:todos", timedelta(seconds=60), lambda: 9) == 9
    assert cache.get_or_compute("trm:2026-01-01", timedelta(seconds=60), lambda: 9) == 2


def test_cola_respeta_su_tope_y_aisla_manejadores_rotos():
    cola = InMemoryEventPublisherAdapter(max_events=3, asynchronous=False)
    recibidos = []
    cola.subscribe(UserCreated, lambda e: 1 / 0)  # un manejador roto
    cola.subscribe(UserCreated, recibidos.append)
    for i in range(5):
        cola.publish(UserCreated(user_id=i, username=f"u{i}", email="a@b.co", name="N", role="MEMBER"))
    cola.publish(GastoCreated(gasto_id=1, nombre_usuario="u1", valor_total_con_iva="1"))
    assert len(cola.recent(10)) == 3
    assert cola.recent(1)[0].name == "GastoCreated"
    assert len(recibidos) == 5


@pytest.mark.parametrize(
    "url",
    [
        "http://www.datos.gov.co/resource/x.json",
        "file:///etc/passwd",
        "https://169.254.169.254/latest/meta-data",
        "https://127.0.0.1/",
        "https://localhost/",
    ],
)
def test_ssrf_bloquea_destinos_inseguros(url):
    with pytest.raises(UnsafeUrlError):
        ensure_public_https(url)


def test_trm_degrada_con_elegancia_si_la_url_es_insegura():
    adaptador = TrmRestAdapter(TrmConfig(url="https://127.0.0.1/trm.json", timeout_seconds=1))
    assert adaptador.trm_for(date(2026, 5, 10)) is None


def test_trm_consulta_y_mapper():
    params = TrmQueryRequest(date(2026, 5, 10)).to_params()
    assert "2026-05-10T00:00:00.000" in params["$where"]
    registro = TrmRecordResponse.from_json(
        {
            "valor": "3747.1",
            "unidad": "COP",
            "vigenciadesde": "2026-05-09T00:00:00.000",
            "vigenciahasta": "2026-05-11T00:00:00.000",
        }
    )
    tasa = TrmMapper.to_exchange_rate(registro)
    assert str(tasa.valor) == "3747.1"
    assert tasa.vigente_desde == date(2026, 5, 9)


@pytest.mark.parametrize(
    ("celda", "esperado"),
    [
        ("=cmd|'/c calc'!A1", "'=cmd|'/c calc'!A1"),
        ('=HYPERLINK("http://x")', '\'=HYPERLINK("http://x")'),
        ("+57 300", "'+57 300"),
        ("@SUM(A1)", "'@SUM(A1)"),
        ("Papelería", "Papelería"),
    ],
)
def test_csv_neutraliza_formulas(celda, esperado):
    assert csv_safe(celda) == esperado
