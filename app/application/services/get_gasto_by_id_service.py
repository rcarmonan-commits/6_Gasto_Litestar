"""Consulta de un gasto por id."""

from app.application.dto.queries.gasto_queries import GetGastoByIdQuery
from app.application.dto.response.gasto_response import GastoResponse
from app.application.mappers.gasto_application_mapper import GastoApplicationMapper
from app.domain.exceptions.gasto_exceptions import GastoNotFoundException
from app.domain.ports.output.gasto_persistence_ports import GetGastoByIdPort


class GetGastoByIdService:
    def __init__(self, by_id: GetGastoByIdPort) -> None:
        self._by_id = by_id

    def execute(self, request: GetGastoByIdQuery) -> GastoResponse:
        gasto = self._by_id.find_by_id(request.gasto_id)
        if gasto is None:
            raise GastoNotFoundException(request.gasto_id)
        gasto.ensure_readable_by(request.actor)
        return GastoApplicationMapper.to_response(gasto)
