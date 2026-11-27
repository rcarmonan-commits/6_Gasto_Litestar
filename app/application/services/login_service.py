"""Inicio de sesión: valida credenciales y entrega el JWT."""

import secrets

from app.application.dto.request.auth_requests import LoginRequest
from app.application.dto.response.user_response import TokenResponse
from app.application.mappers.user_application_mapper import UserApplicationMapper
from app.domain.exceptions.user_exceptions import InvalidCredentialsException
from app.domain.ports.output.password_hasher_port import PasswordHasherPort
from app.domain.ports.output.token_provider_port import TokenProviderPort
from app.domain.ports.output.user_persistence_ports import (
    GetUserByEmailPort,
    GetUserByUsernamePort,
)
from app.domain.value_objects.plain_password import PlainPassword


class LoginService:
    def __init__(
        self,
        by_username: GetUserByUsernamePort,
        by_email: GetUserByEmailPort,
        hasher: PasswordHasherPort,
        tokens: TokenProviderPort,
    ) -> None:
        self._by_username = by_username
        self._by_email = by_email
        self._hasher = hasher
        self._tokens = tokens
        self._hash_senuelo: str | None = None

    def _senuelo(self) -> str:
        """Hash de una clave que nadie conoce, para cuando la cuenta no existe.

        Verificar contra él tarda lo mismo que contra un hash real, así el tiempo de
        respuesta no delata qué usuarios están registrados.
        """
        if self._hash_senuelo is None:
            self._hash_senuelo = self._hasher.hash(PlainPassword.of(secrets.token_urlsafe(24) + "a1"))
        return self._hash_senuelo

    def execute(self, request: LoginRequest) -> TokenResponse:
        identificador = (request.usuario or "").strip().lower()
        # Se puede entrar con el usuario o con el correo.
        if "@" in identificador:
            user = self._by_email.find_by_email(identificador)
        else:
            user = self._by_username.find_by_username(identificador)

        hash_guardado = user.password_hash if user else self._senuelo()
        clave_ok = self._hasher.verify(request.password or "", hash_guardado)

        # Cuenta inexistente, clave mala o cuenta inactiva dan el mismo error.
        if user is None or not clave_ok or not user.is_active:
            raise InvalidCredentialsException()

        emitido = self._tokens.issue(user.as_actor())
        return TokenResponse(
            access_token=emitido.token,
            token_type="Bearer",
            expires_in=emitido.expires_in,
            user=UserApplicationMapper.to_response(user),
        )
