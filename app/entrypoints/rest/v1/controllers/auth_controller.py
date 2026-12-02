"""Autenticación: inicio de sesión, registro público y perfil propio."""

from litestar import Controller, Request, get, post, put
from litestar.datastructures import State
from litestar.di import NamedDependency
from litestar.params import JSONBody

from app.application.dto.queries.user_queries import GetProfileQuery
from app.application.dto.request.auth_requests import LoginRequest
from app.config.container import Container
from app.domain.exceptions.user_exceptions import InvalidCredentialsException
from app.domain.value_objects.actor import Actor
from app.entrypoints.rest.v1.dto.request.auth_request_dto import LoginRequestDto, RegisterRequestDto
from app.entrypoints.rest.v1.dto.request.user_request_dto import UpdateProfileRequestDto
from app.entrypoints.rest.v1.dto.response.response_dto import TokenResponseDto, UserResponseDto
from app.entrypoints.rest.v1.mappers.user_rest_mapper import UserRestMapper
from app.entrypoints.rest.v1.security import security_log
from app.entrypoints.rest.v1.security.client_ip import client_ip
from app.entrypoints.rest.v1.security.login_rate_limiter import TooManyAttemptsException
from app.entrypoints.rest.v1.swagger.openapi_config import SECURITY

PUBLICA = {"exclude_from_auth": True}


class AuthController(Controller):
    path = "/api/v1/auth"
    tags = ["Autenticación"]

    @post("/login", opt=PUBLICA, status_code=200, sync_to_thread=True)
    def login(
        self, request: Request, data: JSONBody[LoginRequestDto], container: NamedDependency[Container]
    ) -> TokenResponseDto:
        """Inicia sesión con usuario (o correo) y contraseña. Devuelve el JWT.

        Tras 5 intentos fallidos desde el mismo origen en 15 minutos responde 429.
        """
        limitador = request.app.state.login_limiter
        origen = client_ip(request, container.settings.trust_proxy_headers)
        try:
            limitador.check(origen)
        except TooManyAttemptsException:
            security_log.login_blocked(request, data.usuario)
            raise
        try:
            token = container.login.execute(LoginRequest(usuario=data.usuario, password=data.password))
        except InvalidCredentialsException:
            limitador.record_failure(origen)
            security_log.login_failed(request, data.usuario)
            raise
        limitador.reset(origen)
        security_log.login_ok(request, token.user.username)
        return UserRestMapper.to_token_dto(token)

    @post("/registro", opt=PUBLICA, sync_to_thread=True)
    def register(
        self, data: JSONBody[RegisterRequestDto], container: NamedDependency[Container]
    ) -> UserResponseDto:
        """Registro público de una cuenta nueva. Siempre queda con el rol MEMBER."""
        creado = container.register_user.execute(UserRestMapper.to_register_command(data))
        return UserRestMapper.to_dto(creado)

    @get("/perfil", security=SECURITY, sync_to_thread=True)
    def profile(
        self, request: Request[Actor, str, State], container: NamedDependency[Container]
    ) -> UserResponseDto:
        """La cuenta dueña del token."""
        return UserRestMapper.to_dto(container.get_profile.execute(GetProfileQuery(actor=request.user)))

    @put("/perfil", security=SECURITY, sync_to_thread=True)
    def update_profile(
        self,
        request: Request[Actor, str, State],
        data: JSONBody[UpdateProfileRequestDto],
        container: NamedDependency[Container],
    ) -> UserResponseDto:
        """Cambia el nombre, el correo o la contraseña propios. Rol y estado no se tocan aquí."""
        comando = UserRestMapper.to_profile_command(request.user, data)
        return UserRestMapper.to_dto(container.update_profile.execute(comando))
