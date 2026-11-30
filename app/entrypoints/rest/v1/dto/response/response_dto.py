"""Respuestas JSON de la API v1.

Los importes salen como número JSON con dos decimales. Ninguna respuesta de cuenta
tiene campo de contraseña: no existe en el modelo, así que no hay cómo filtrarla.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, PlainSerializer

# ruff: noqa: N815

Money = Annotated[Decimal, PlainSerializer(lambda v: float(v), return_type=float, when_used="json")]


class UserResponseDto(BaseModel):
    id: int
    username: str
    nombre: str
    email: str
    rol: str
    estado: str
    creadoEn: datetime | None
    actualizadoEn: datetime | None


class TokenResponseDto(BaseModel):
    accessToken: str
    tokenType: str
    expiresIn: int
    usuario: UserResponseDto


class GastoResponseDto(BaseModel):
    id: int
    fecha: date
    valorTotalSinIVA: Money
    ivaTotal: Money
    valorTotalConIVA: Money
    nombreUsuario: str
    lugar: str
    descripcion: str | None
    tarifaIva: str | None
    tarifaEfectiva: Money
    creadoEn: datetime | None
    actualizadoEn: datetime | None


class GastoConversionResponseDto(BaseModel):
    gastoId: int
    fecha: date
    valorTotalConIVA: Money
    trmDisponible: bool
    trm: Money | None
    vigenciaDesde: date | None
    vigenciaHasta: date | None
    valorEnUSD: Money | None
    fuente: str
    mensaje: str


class UserPageDto(BaseModel):
    items: list[UserResponseDto]
    total: int
    page: int
    size: int
    pages: int


class GastoPageDto(BaseModel):
    items: list[GastoResponseDto]
    total: int
    page: int
    size: int
    pages: int


class ReportResponseDto(BaseModel):
    nombre: str
    descripcion: str
    filtros: dict[str, Any]
    columnas: list[str]
    filas: list[dict[str, Any]]
    totales: dict[str, Any]


class CatalogItemDto(BaseModel):
    codigo: str
    descripcion: str
    porcentaje: Money | None = None


class CatalogsResponseDto(BaseModel):
    tarifasIva: list[CatalogItemDto]
    roles: list[CatalogItemDto]
    estados: list[CatalogItemDto]


class EventResponseDto(BaseModel):
    evento: str
    ocurrioEn: datetime
    realizadoPor: str | None
    datos: dict[str, Any]


class HealthResponseDto(BaseModel):
    estado: str
    servicio: str
    version: str
    entorno: str
    baseDeDatos: str
    motor: str
    activoDesde: datetime
    segundosActivo: int


class ErrorResponseDto(BaseModel):
    status: int
    error: str
    codigo: str
    mensaje: str
    ruta: str
    fecha: datetime
    detalles: list[dict[str, Any]] | None = None
