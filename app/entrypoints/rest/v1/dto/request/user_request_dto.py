"""Cuerpos JSON para gestionar cuentas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Rol = Literal["ADMIN", "MEMBER", "REVIEWER"]
Estado = Literal["ACTIVE", "INACTIVE"]


class CreateUserRequestDto(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "username": "pedro.revisor",
                    "nombre": "Pedro Gómez",
                    "email": "pedro.gomez@ejemplo.com",
                    "password": "Revisor2026",
                    "rol": "REVIEWER",
                    "estado": "ACTIVE",
                }
            ]
        },
    )

    username: str = Field(min_length=3, max_length=40)
    nombre: str = Field(min_length=3, max_length=100)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=8, max_length=72)
    rol: Rol = "MEMBER"
    estado: Estado = "ACTIVE"


class UpdateUserRequestDto(BaseModel):
    """Todos los campos son opcionales: solo cambia lo que se envía."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"nombre": "Pedro A. Gómez", "rol": "MEMBER"}]},
    )

    nombre: str | None = Field(default=None, min_length=3, max_length=100)
    email: str | None = Field(default=None, min_length=5, max_length=160)
    password: str | None = Field(default=None, min_length=8, max_length=72)
    rol: Rol | None = None
    estado: Estado | None = None


class UpdateProfileRequestDto(BaseModel):
    """Cambios sobre la propia cuenta. Para cambiar la contraseña se pide la actual."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {"nombre": "María F. Ruiz", "passwordActual": "actual", "passwordNueva": "Nueva2026x"}
            ]
        },
    )

    nombre: str | None = Field(default=None, min_length=3, max_length=100)
    email: str | None = Field(default=None, min_length=5, max_length=160)
    passwordActual: str | None = Field(default=None, max_length=128)  # noqa: N815
    passwordNueva: str | None = Field(default=None, min_length=8, max_length=72)  # noqa: N815
