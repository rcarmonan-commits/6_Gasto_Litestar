"""Las siete proyecciones analíticas (lado Q de CQRS).

Todas parten de la misma lectura de la base, guardada en caché 60 segundos: una
pantalla que pida los siete reportes golpea la base una sola vez. Cualquier escritura
de gastos invalida esa caché, así que nunca se muestra un dato viejo.

Cada reporte aplica su propio juego de filtros sobre esa lectura.
"""

from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import timedelta
from decimal import Decimal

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
from app.application.mappers.gasto_application_mapper import GastoApplicationMapper
from app.application.services.gasto_support import GASTOS_CACHE_PREFIX
from app.common.helpers.money import to_money
from app.domain.constants.iva_rate import IvaRate
from app.domain.exceptions.domain_exception import InvalidValueException
from app.domain.models.gasto import Gasto
from app.domain.models.gasto_search_criteria import GastoSearchCriteria
from app.domain.ports.output.gasto_persistence_ports import SearchGastosPort
from app.domain.ports.output.infrastructure_ports import CachePort
from app.domain.ports.output.user_persistence_ports import GetAllUsersPort
from app.domain.value_objects.actor import Actor

_TTL = timedelta(seconds=60)
_CLAVE_TODOS = GASTOS_CACHE_PREFIX + "todos"
_SIN_TARIFA = "SIN_TARIFA"  # gastos registrados con importes explícitos, no con tarifa


class GastoReportService:
    def __init__(self, search: SearchGastosPort, users: GetAllUsersPort, cache: CachePort) -> None:
        self._search = search
        self._users = users
        self._cache = cache

    # --- 1. IVA por tarifa ----------------------------------------------------------

    def iva(self, query: IvaReportQuery) -> ReportResponse:
        tarifa = IvaRate.from_name(query.tarifa_iva) if query.tarifa_iva else None
        criterios = GastoSearchCriteria(fecha_desde=query.desde, fecha_hasta=query.hasta, tarifa_iva=tarifa)
        gastos = self._filtered(query.actor, criterios)
        grupos = _group(gastos, lambda g: g.tarifa_iva.value if g.tarifa_iva else _SIN_TARIFA)
        filas = [{"tarifaIva": clave, **_sumas(items)} for clave, items in sorted(grupos.items())]
        return ReportResponse(
            nombre="iva",
            descripcion="Base, IVA y total agrupados por tarifa de IVA",
            filtros={"desde": query.desde, "hasta": query.hasta, "tarifaIva": query.tarifa_iva},
            columnas=["tarifaIva", "cantidad", "valorTotalSinIVA", "ivaTotal", "valorTotalConIVA"],
            filas=filas,
            totales=_sumas(gastos),
        )

    # --- 2. Por lugar ---------------------------------------------------------------

    def lugares(self, query: PlaceReportQuery) -> ReportResponse:
        criterios = GastoSearchCriteria(
            lugar=(query.lugar or "").strip() or None,
            fecha_desde=query.desde,
            fecha_hasta=query.hasta,
        )
        gastos = self._filtered(query.actor, criterios)
        grupos = _group(gastos, lambda g: g.lugar.value)
        filas = []
        for lugar, items in grupos.items():
            sumas = _sumas(items)
            promedio = to_money(sumas["valorTotalConIVA"] / sumas["cantidad"])
            filas.append({"lugar": lugar, **sumas, "promedio": promedio})
        filas.sort(key=lambda fila: fila["valorTotalConIVA"], reverse=True)
        return ReportResponse(
            nombre="lugares",
            descripcion="Gasto acumulado por lugar, de mayor a menor",
            filtros={"lugar": query.lugar, "desde": query.desde, "hasta": query.hasta},
            columnas=["lugar", "cantidad", "valorTotalSinIVA", "ivaTotal", "valorTotalConIVA", "promedio"],
            filas=filas,
            totales=_sumas(gastos),
        )

    # --- 3. Por usuario -------------------------------------------------------------

    def usuarios(self, query: UserReportQuery) -> ReportResponse:
        criterios = GastoSearchCriteria(
            nombre_usuario=(query.nombre_usuario or "").strip().lower() or None,
            monto_minimo=query.monto_minimo,
            monto_maximo=query.monto_maximo,
        )
        gastos = self._filtered(query.actor, criterios)
        grupos = _group(gastos, lambda g: g.nombre_usuario.value)
        filas = [{"nombreUsuario": usuario, **_sumas(items)} for usuario, items in grupos.items()]
        filas.sort(key=lambda fila: fila["valorTotalConIVA"], reverse=True)
        return ReportResponse(
            nombre="usuarios",
            descripcion="Gasto acumulado por cuenta responsable",
            filtros={
                "nombreUsuario": query.nombre_usuario,
                "montoMinimo": query.monto_minimo,
                "montoMaximo": query.monto_maximo,
            },
            columnas=["nombreUsuario", "cantidad", "valorTotalSinIVA", "ivaTotal", "valorTotalConIVA"],
            filas=filas,
            totales=_sumas(gastos),
        )

    # --- 4. Mensual -----------------------------------------------------------------

    def mensual(self, query: MonthlyReportQuery) -> ReportResponse:
        criterios = GastoSearchCriteria(fecha_desde=query.desde, fecha_hasta=query.hasta)
        gastos = self._filtered(query.actor, criterios)
        grupos = _group(gastos, lambda g: g.fecha.value.strftime("%Y-%m"))
        filas = [{"mes": mes, **_sumas(items)} for mes, items in sorted(grupos.items())]
        return ReportResponse(
            nombre="mensual",
            descripcion="Evolución mes a mes",
            filtros={"desde": query.desde, "hasta": query.hasta},
            columnas=["mes", "cantidad", "valorTotalSinIVA", "ivaTotal", "valorTotalConIVA"],
            filas=filas,
            totales=_sumas(gastos),
        )

    # --- 5. Top ---------------------------------------------------------------------

    def top(self, query: TopReportQuery) -> ReportResponse:
        if not 1 <= query.limite <= 50:
            raise InvalidValueException("limite debe estar entre 1 y 50")
        criterios = GastoSearchCriteria(lugar=(query.lugar or "").strip() or None)
        gastos = sorted(
            self._filtered(query.actor, criterios),
            key=lambda g: g.valor_total_con_iva,
            reverse=True,
        )[: query.limite]
        filas = [
            {
                "posicion": posicion,
                "id": g.id,
                "fecha": g.fecha.value,
                "nombreUsuario": g.nombre_usuario.value,
                "lugar": g.lugar.value,
                "valorTotalConIVA": g.valor_total_con_iva,
            }
            for posicion, g in enumerate(gastos, start=1)
        ]
        return ReportResponse(
            nombre="top",
            descripcion=f"Los {query.limite} gastos de mayor valor",
            filtros={"limite": query.limite, "lugar": query.lugar},
            columnas=["posicion", "id", "fecha", "nombreUsuario", "lugar", "valorTotalConIVA"],
            filas=filas,
        )

    # --- 6. Detalle con todos los criterios combinados ------------------------------

    def detalle(self, query: DetailReportQuery) -> ReportResponse:
        criterios = GastoApplicationMapper.to_criteria(query.filters)
        gastos = sorted(
            self._filtered(query.actor, criterios),
            key=lambda g: (g.fecha.value, g.id or 0),
            reverse=True,
        )
        filas = [
            {
                "id": g.id,
                "fecha": g.fecha.value,
                "nombreUsuario": g.nombre_usuario.value,
                "lugar": g.lugar.value,
                "descripcion": g.descripcion.value or "",
                "tarifaIva": g.tarifa_iva.value if g.tarifa_iva else _SIN_TARIFA,
                "valorTotalSinIVA": g.valor_total_sin_iva,
                "ivaTotal": g.iva_total,
                "valorTotalConIVA": g.valor_total_con_iva,
            }
            for g in gastos
        ]
        f = query.filters
        return ReportResponse(
            nombre="detalle",
            descripcion="Detalle de gastos con todos los criterios combinados",
            filtros={
                "nombreUsuario": f.nombre_usuario,
                "desde": f.fecha_desde,
                "hasta": f.fecha_hasta,
                "lugar": f.lugar,
                "tarifaIva": f.tarifa_iva,
                "montoMinimo": f.monto_minimo,
                "montoMaximo": f.monto_maximo,
                "texto": f.texto,
            },
            columnas=[
                "id",
                "fecha",
                "nombreUsuario",
                "lugar",
                "descripcion",
                "tarifaIva",
                "valorTotalSinIVA",
                "ivaTotal",
                "valorTotalConIVA",
            ],
            filas=filas,
            totales=_sumas(gastos),
        )

    # --- 7. Cuentas por rol ---------------------------------------------------------

    def roles(self, query: RoleReportQuery) -> ReportResponse:
        query.actor.ensure_can_read_reports()
        conteo = self._users.count_by_role()
        filas = [{"rol": rol, "cuentas": conteo.get(rol, 0)} for rol in ("ADMIN", "MEMBER", "REVIEWER")]
        return ReportResponse(
            nombre="roles",
            descripcion="Cantidad de cuentas por rol",
            filtros={},
            columnas=["rol", "cuentas"],
            filas=filas,
            totales={"cuentas": sum(conteo.values())},
        )

    # --- Apoyo ----------------------------------------------------------------------

    def _filtered(self, actor: Actor, criterios: GastoSearchCriteria) -> list[Gasto]:
        actor.ensure_can_read_reports()
        todos = self._cache.get_or_compute(
            _CLAVE_TODOS, _TTL, lambda: self._search.find_all_matching(GastoSearchCriteria())
        )
        return [gasto for gasto in todos if criterios.matches(gasto)]


def _group(gastos: Iterable[Gasto], clave: Callable[[Gasto], str]) -> dict[str, list[Gasto]]:
    grupos: dict[str, list[Gasto]] = defaultdict(list)
    for gasto in gastos:
        grupos[clave(gasto)].append(gasto)
    return grupos


def _sumas(gastos: Iterable[Gasto]) -> dict[str, Decimal | int]:
    lista = list(gastos)
    return {
        "cantidad": len(lista),
        "valorTotalSinIVA": to_money(sum((g.valor_total_sin_iva for g in lista), Decimal(0))),
        "ivaTotal": to_money(sum((g.iva_total for g in lista), Decimal(0))),
        "valorTotalConIVA": to_money(sum((g.valor_total_con_iva for g in lista), Decimal(0))),
    }
