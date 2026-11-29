"""Casos de uso de gastos con adaptadores en memoria: sin HTTP ni base de datos."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.application.dto.command.gasto_commands import (
    CreateGastoCommand,
    DeleteGastoCommand,
    GastoData,
    UpdateGastoCommand,
)
from app.application.dto.queries.gasto_queries import (
    GastoFilters,
    GetAllGastosQuery,
    IvaReportQuery,
    TopReportQuery,
)
from app.application.services.create_gasto_service import CreateGastoService
from app.application.services.delete_gasto_service import DeleteGastoService
from app.application.services.gasto_report_service import GastoReportService
from app.application.services.gasto_support import GastoOwnerResolver
from app.application.services.get_all_gastos_service import GetAllGastosService
from app.application.services.update_gasto_service import UpdateGastoService
from app.common.helpers.clock import today_in_colombia
from app.domain.exceptions.domain_exception import AccessDeniedException
from app.domain.exceptions.gasto_exceptions import (
    GastoNotFoundException,
    InvalidGastoOwnerException,
)

AYER = today_in_colombia() - timedelta(days=1)


def _data(**cambios) -> GastoData:
    base = dict(
        fecha=AYER, valor_total_sin_iva=Decimal("100000"), tarifa_iva="GENERAL", lugar="Tienda Central"
    )
    base.update(cambios)
    return GastoData(**base)


@pytest.fixture
def servicios(memoria):
    owners = GastoOwnerResolver(memoria.users)
    return {
        "crear": CreateGastoService(memoria.gastos, owners, memoria.cache, memoria.events),
        "editar": UpdateGastoService(memoria.gastos, memoria.gastos, owners, memoria.cache, memoria.events),
        "borrar": DeleteGastoService(memoria.gastos, memoria.gastos, memoria.cache, memoria.events),
        "listar": GetAllGastosService(memoria.gastos),
        "reportes": GastoReportService(memoria.gastos, memoria.users, memoria.cache),
    }


def test_member_registra_a_su_nombre(memoria, servicios):
    gasto = servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data()))
    assert gasto.nombre_usuario == "maria"
    assert gasto.valor_total_con_iva == Decimal("119000.00")
    assert memoria.events.recent(1)[0].name == "GastoCreated"


def test_member_no_carga_gastos_a_otra_cuenta(memoria, servicios):
    with pytest.raises(AccessDeniedException):
        servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data(nombre_usuario="carlos")))


def test_admin_carga_a_otra_cuenta_si_existe(memoria, servicios):
    gasto = servicios["crear"].execute(CreateGastoCommand(memoria.admin, _data(nombre_usuario="carlos")))
    assert gasto.nombre_usuario == "carlos"
    with pytest.raises(InvalidGastoOwnerException):
        servicios["crear"].execute(CreateGastoCommand(memoria.admin, _data(nombre_usuario="fantasma")))


def test_revisor_no_registra(memoria, servicios):
    with pytest.raises(AccessDeniedException, match="solo lectura"):
        servicios["crear"].execute(CreateGastoCommand(memoria.revisor, _data()))


def test_member_no_modifica_gasto_ajeno(memoria, servicios):
    gasto = servicios["crear"].execute(CreateGastoCommand(memoria.carlos, _data()))
    with pytest.raises(AccessDeniedException):
        servicios["editar"].execute(UpdateGastoCommand(memoria.maria, gasto.id, _data(lugar="Otro lugar")))


def test_modificar_vuelve_a_aplicar_la_regla_del_iva(memoria, servicios):
    gasto = servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data()))
    editado = servicios["editar"].execute(
        UpdateGastoCommand(memoria.maria, gasto.id, _data(tarifa_iva="REDUCIDA"))
    )
    assert editado.iva_total == Decimal("5000.00")


def test_solo_admin_elimina_y_404_si_no_existe(memoria, servicios):
    gasto = servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data()))
    with pytest.raises(AccessDeniedException):
        servicios["borrar"].execute(DeleteGastoCommand(memoria.maria, gasto.id))
    servicios["borrar"].execute(DeleteGastoCommand(memoria.admin, gasto.id))
    with pytest.raises(GastoNotFoundException):
        servicios["borrar"].execute(DeleteGastoCommand(memoria.admin, gasto.id))


def test_member_solo_lista_lo_suyo_aunque_filtre_por_otro(memoria, servicios):
    servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data()))
    servicios["crear"].execute(CreateGastoCommand(memoria.carlos, _data()))
    pagina = servicios["listar"].execute(
        GetAllGastosQuery(memoria.maria, GastoFilters(nombre_usuario="carlos"))
    )
    assert {g.nombre_usuario for g in pagina.items} == {"maria"}


def test_filtros_combinados(memoria, servicios):
    servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data(lugar="Hotel Caribe")))
    servicios["crear"].execute(
        CreateGastoCommand(memoria.maria, _data(lugar="Papelería", tarifa_iva="EXENTA"))
    )
    pagina = servicios["listar"].execute(
        GetAllGastosQuery(
            memoria.admin, GastoFilters(lugar="caribe", tarifa_iva="GENERAL", monto_minimo=Decimal("100000"))
        )
    )
    assert [g.lugar for g in pagina.items] == ["Hotel Caribe"]


def test_reporte_iva_agrupa_por_tarifa_y_la_cache_se_invalida(memoria, servicios):
    servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data()))
    primero = servicios["reportes"].iva(IvaReportQuery(memoria.admin))
    assert primero.totales["cantidad"] == 1
    # Una escritura invalida la caché: el reporte siguiente ya ve el gasto nuevo.
    servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data(tarifa_iva="EXENTA")))
    segundo = servicios["reportes"].iva(IvaReportQuery(memoria.admin))
    assert segundo.totales["cantidad"] == 2
    assert {f["tarifaIva"] for f in segundo.filas} == {"GENERAL", "EXENTA"}


def test_reportes_vedados_al_member(memoria, servicios):
    with pytest.raises(AccessDeniedException):
        servicios["reportes"].top(TopReportQuery(memoria.maria))


def test_fecha_hoy_aceptada(memoria, servicios):
    gasto = servicios["crear"].execute(CreateGastoCommand(memoria.maria, _data(fecha=today_in_colombia())))
    assert gasto.fecha == today_in_colombia()
    assert gasto.fecha > date(2000, 1, 1)
