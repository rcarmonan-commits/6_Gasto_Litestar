"""Cuerpos JSON de autenticación y registro.

Pydantic valida la FORMA (tipos, longitudes, campos obligatorios) y responde 400 si no
cuadra. Las reglas del NEGOCIO las decide el dominio: validar el formato no es validar
el negocio.
"""

from pydantic import BaseModel, ConfigDict, Field


class LoginRequestDto(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"usuario": "maria.demo", "password": "tu-contraseña"}]},
    )

    usuario: str = Field(min_length=3, max_length=160, description="Username o correo de la cuenta")
    password: str = Field(min_length=1, max_length=128)


class RegisterRequestDto(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "username": "ana.torres",
                    "nombre": "Ana Torres",
                    "email": "ana.torres@ejemplo.com",
                    "password": "Segura2026",
                }
            ]
        },
    )

    username: str = Field(min_length=3, max_length=40, description="Identificador de la cuenta, inmutable")
    nombre: str = Field(min_length=3, max_length=100)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(
        min_length=8, max_length=72, description="Mínimo 8 caracteres, con letras y números"
    )
