"""Convierte un reporte a JSON o a CSV.

El CSV está blindado contra la inyección de fórmulas: si una celda empieza por =, +,
-, @, tabulador o retorno, Excel la ejecutaría como fórmula (por ejemplo
=HYPERLINK(...) o =cmd|'/c calc'!A1). A esas celdas se les antepone un apóstrofo y
quedan como texto.
"""

import csv
import io
from datetime import date, datetime
from decimal import Decimal

from app.application.dto.response.report_response import ReportResponse
from app.entrypoints.rest.v1.dto.response.response_dto import ReportResponseDto

_PELIGROSOS = ("=", "+", "-", "@", "\t", "\r")


def csv_safe(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return f"{value:.2f}"  # los importes son números: un negativo no es fórmula
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    texto = str(value)
    return "'" + texto if texto.startswith(_PELIGROSOS) else texto


def _json_value(value: object) -> object:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


class ReportRestMapper:
    @staticmethod
    def to_dto(report: ReportResponse) -> ReportResponseDto:
        return ReportResponseDto(
            nombre=report.nombre,
            descripcion=report.descripcion,
            filtros={k: _json_value(v) for k, v in report.filtros.items() if v not in (None, "")},
            columnas=report.columnas,
            filas=[{k: _json_value(v) for k, v in fila.items()} for fila in report.filas],
            totales={k: _json_value(v) for k, v in report.totales.items()},
        )

    @staticmethod
    def to_csv(report: ReportResponse) -> str:
        salida = io.StringIO()
        # BOM UTF-8: Excel en español abre bien las tildes y la ñ.
        salida.write("﻿")
        escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")
        escritor.writerow([csv_safe(c) for c in report.columnas])
        for fila in report.filas:
            escritor.writerow([csv_safe(fila.get(columna)) for columna in report.columnas])
        return salida.getvalue()
