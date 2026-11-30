"""CRUD de cuentas. Todo el controlador exige el rol ADMIN (guard solo_admin)."""

from typing import Annotated

from litestar import Controller, Request, delete, get, post, put
from litestar.datastructures import State
from litestar.di import NamedDependency
from litestar.params import FromPath, JSONBody, QueryParameter

from app.application.dto.command.user_commands import DeleteUserCommand
from app.application.dto.queries.user_queries import GetAllUsersQuery, GetUserByIdQuery
from app.config.container import Container
from app.domain.value_objects.actor import Actor
from app.entrypoints.rest.v1.dto.request.user_request_dto import (
    CreateUserRequestDto,
    UpdateUserRequestDto,
)
from app.entrypoints.rest.v1.dto.response.response_dto import UserPageDto, UserResponseDto
from app.entrypoints.rest.v1.mappers.user_rest_mapper import UserRestMapper
from app.entrypoints.rest.v1.security.guards import solo_admin
from app.entrypoints.rest.v1.swagger.openapi_config import SECURITY

AuthRequest = Request[Actor, str, State]


class UserController(Controller):
    path = "/api/v1/usuarios"
    tags = ["Usuarios"]
    guards = [solo_admin]
    security = SECURITY

    @get("/", sync_to_thread=True)
    def list_users(
        self,
        request: AuthRequest,
        container: NamedDependency[Container],
        page: Annotated[int, QueryParameter(ge=1)] = 1,
        size: Annotated[int, QueryParameter(ge=1, le=100)] = 20,
    ) -> UserPageDto:
        """Lista paginada de cuentas."""
        pagina = container.get_all_users.execute(GetAllUsersQuery(request.user, page, size))
        return UserRestMapper.to_page_dto(pagina)

    @post("/", sync_to_thread=True)
    def create_user(
        self,
        request: AuthRequest,
        data: JSONBody[CreateUserRequestDto],
        container: NamedDependency[Container],
    ) -> UserResponseDto:
        """Crea una cuenta con el rol y el estado indicados."""
        creado = container.create_user.execute(UserRestMapper.to_create_command(request.user, data))
        return UserRestMapper.to_dto(creado)

    @get("/{user_id:int}", sync_to_thread=True)
    def get_user(
        self, request: AuthRequest, user_id: FromPath[int], container: NamedDependency[Container]
    ) -> UserResponseDto:
        """Consulta una cuenta por id."""
        return UserRestMapper.to_dto(
            container.get_user_by_id.execute(GetUserByIdQuery(request.user, user_id))
        )

    @put("/{user_id:int}", sync_to_thread=True)
    def update_user(
        self,
        request: AuthRequest,
        user_id: FromPath[int],
        data: JSONBody[UpdateUserRequestDto],
        container: NamedDependency[Container],
    ) -> UserResponseDto:
        """Modifica una cuenta. Solo cambian los campos enviados.

        No se puede quitar el rol ni desactivar al último administrador activo (409).
        """
        comando = UserRestMapper.to_update_command(request.user, user_id, data)
        return UserRestMapper.to_dto(container.update_user.execute(comando))

    @delete("/{user_id:int}", sync_to_thread=True)
    def delete_user(
        self, request: AuthRequest, user_id: FromPath[int], container: NamedDependency[Container]
    ) -> None:
        """Elimina una cuenta.

        Responde 409 si la cuenta tiene gastos (se debe desactivar), si es la propia o si
        es el último administrador.
        """
        container.delete_user.execute(DeleteUserCommand(request.user, user_id))
