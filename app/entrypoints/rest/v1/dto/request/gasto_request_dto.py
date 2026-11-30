"""Cuerpo JSON de un gasto, con los nombres exactos del Ejercicio 6."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# Los nombres en camelCase son los atributos que fija el enunciado del ejercicio.
# ruff: noqa: N815


class GastoRequestDto(BaseModel):
    """Dos formas de enviar los importes.

    1. Con `tarifaIva`: el sistema liquida `ivaTotal` y `valorTotalConIVA`.
    2. Sin tarifa: se envían los tres importes y deben cuadrar
       (`valorTotalSinIVA + ivaTotal = valorTotalConIVA`), o la API responde 422.
    """

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "fecha": "2026-11-20",
                    "valorTotalSinIVA": 100000,
                    "tarifaIva": "GENERAL",
                    "lugar": "Ferretería El Constructor",
                    "descripcion": "Herramientas para mantenimiento",
                },
                {
                    "fecha": "2026-11-21",
                    "valorTotalSinIVA": 50000,
                    "ivaTotal": 9500,
                    "valorTotalConIVA": 59500,
                    "lugar": "Papelería El Estudiante",
                },
            ]
        },
    )

    fecha: date = Field(description="Fecha del gasto (AAAA-MM-DD). No puede ser futura")
    valorTotalSinIVA: Decimal = Field(gt=0, max_digits=14, decimal_places=4, description="Base gravable")
    ivaTotal: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=4)
    valorTotalConIVA: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=4)
    tarifaIva: Literal["GENERAL", "REDUCIDA", "EXENTA"] | None = Field(
        default=None, description="GENERAL 19 %, REDUCIDA 5 %, EXENTA 0 %"
    )
    nombreUsuario: str | None = Field(
        default=None,
        max_length=40,
        description="Cuenta dueña del gasto. Si no se envía, es la de quien lo registra. "
        "Solo un ADMIN puede cargarlo a otra cuenta",
    )
    lugar: str = Field(min_length=3, max_length=120)
    descripcion: str | None = Field(default=None, max_length=500)
