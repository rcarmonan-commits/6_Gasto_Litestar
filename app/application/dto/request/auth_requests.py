"""Peticiones de la aplicación que no son comandos ni consultas de negocio."""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class LoginRequest:
    """Credenciales para abrir sesión. El usuario puede ser el username o el correo."""

    usuario: str
    password: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class AuthenticateRequest:
    """Un token que llega en la cabecera Authorization y hay que validar."""

    token: str = field(repr=False)
