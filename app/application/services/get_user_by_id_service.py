"""Consulta de una cuenta: el administrador ve cualquiera; los demás, solo la propia."""

from app.application.dto.queries.user_queries import GetUserByIdQuery
from app.application.dto.response.user_response import UserResponse
from app.application.mappers.user_application_mapper import UserApplicationMapper
from app.domain.exceptions.domain_exception import AccessDeniedException
from app.domain.exceptions.user_exceptions import UserNotFoundException
from app.domain.ports.output.user_persistence_ports import GetUserByIdPort


class GetUserByIdService:
    def __init__(self, by_id: GetUserByIdPort) -> None:
        self._by_id = by_id

    def execute(self, request: GetUserByIdQuery) -> UserResponse:
        if not (request.actor.is_admin or request.actor.is_self(request.user_id)):
            raise AccessDeniedException("Solo puedes consultar tu propia cuenta")
        user = self._by_id.find_by_id(request.user_id)
        if user is None:
            raise UserNotFoundException(f"No existe una cuenta con id {request.user_id}")
        return UserApplicationMapper.to_response(user)
