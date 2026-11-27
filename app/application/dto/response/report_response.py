"""Un reporte con forma de tabla.

Todos los reportes comparten esta forma: columnas, filas y totales. Gracias a eso un
solo exportador produce el CSV de cualquiera de ellos.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ReportResponse:
    nombre: str
    descripcion: str
    filtros: dict[str, object]
    columnas: list[str]
    filas: list[dict[str, object]]
    totales: dict[str, object] = field(default_factory=dict)
