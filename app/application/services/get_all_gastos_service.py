"""Listado paginado de gastos con sus ocho filtros."""

from app.application.dto.queries.gasto_queries import GetAllGastosQuery
from app.application.dto.response.gasto_response import GastoResponse
from app.application.dto.response.page_response import PageResponse
from app.application.mappers.gasto_application_mapper import GastoApplicationMapper
from app.domain.models.gasto_search_criteria import PageRequest
from app.domain.ports.output.gasto_persistence_ports import SearchGastosPort


class GetAllGastosService:
    def __init__(self, search: SearchGastosPort) -> None:
        self._search = search

    def execute(self, request: GetAllGastosQuery) -> PageResponse[GastoResponse]:
        criterios = GastoApplicationMapper.to_criteria(request.filters)
        # Un MEMBER solo ve lo suyo, aunque pida el usuario de otro en los filtros.
        if not request.actor.can_read_all_gastos:
            criterios = criterios.restricted_to(request.actor.username)
        pagina = self._search.search(criterios, PageRequest(page=request.page, size=request.size))
        return GastoApplicationMapper.to_page(pagina)
