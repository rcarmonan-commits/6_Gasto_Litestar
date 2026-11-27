"""Valores válidos para los campos cerrados de la API."""

from app.application.dto.response.gasto_response import CatalogItemResponse, CatalogsResponse
from app.domain.constants.iva_rate import IvaRate
from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus

_DESCRIPCION_TARIFA = {
    IvaRate.GENERAL: "Tarifa general del IVA",
    IvaRate.REDUCIDA: "Tarifa diferencial (bienes y servicios de la canasta reducida)",
    IvaRate.EXENTA: "Bienes y servicios exentos o excluidos",
}
_DESCRIPCION_ROL = {
    UserRole.ADMIN: "Gestiona cuentas y todos los gastos; el único que elimina",
    UserRole.MEMBER: "Registra y edita solo sus propios gastos",
    UserRole.REVIEWER: "Lee todos los gastos y los reportes, sin modificar nada",
}
_DESCRIPCION_ESTADO = {
    UserStatus.ACTIVE: "Puede iniciar sesión y recibir gastos",
    UserStatus.INACTIVE: "No inicia sesión ni recibe gastos; conserva su historial",
}


class GetCatalogsService:
    def execute(self) -> CatalogsResponse:
        return CatalogsResponse(
            tarifas_iva=[CatalogItemResponse(t.value, _DESCRIPCION_TARIFA[t], t.percentage) for t in IvaRate],
            roles=[CatalogItemResponse(r.value, _DESCRIPCION_ROL[r]) for r in UserRole],
            estados=[CatalogItemResponse(s.value, _DESCRIPCION_ESTADO[s]) for s in UserStatus],
        )
