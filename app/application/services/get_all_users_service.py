"""Listado paginado de cuentas, solo para administradores."""

from app.application.dto.queries.user_queries import GetAllUsersQuery
from app.application.dto.response.page_response import PageResponse
from app.application.dto.response.user_response import UserResponse
from app.application.mappers.user_application_mapper import UserApplicationMapper
from app.domain.models.gasto_search_criteria import PageRequest
from app.domain.ports.output.user_persistence_ports import GetAllUsersPort


class GetAllUsersService:
    def __init__(self, all_users: GetAllUsersPort) -> None:
        self._all_users = all_users

    def execute(self, request: GetAllUsersQuery) -> PageResponse[UserResponse]:
        request.actor.ensure_admin("listar las cuentas")
        pagina = self._all_users.find_all(PageRequest(page=request.page, size=request.size))
        return UserApplicationMapper.to_page(pagina)
