"""La cuenta de quien pregunta, a partir de su token."""

from app.application.dto.queries.user_queries import GetProfileQuery
from app.application.dto.response.user_response import UserResponse
from app.application.mappers.user_application_mapper import UserApplicationMapper
from app.domain.exceptions.user_exceptions import UserNotFoundException
from app.domain.ports.output.user_persistence_ports import GetUserByIdPort


class GetProfileService:
    def __init__(self, by_id: GetUserByIdPort) -> None:
        self._by_id = by_id

    def execute(self, request: GetProfileQuery) -> UserResponse:
        user = self._by_id.find_by_id(request.actor.user_id)
        if user is None:
            raise UserNotFoundException("Tu cuenta ya no existe")
        return UserApplicationMapper.to_response(user)
