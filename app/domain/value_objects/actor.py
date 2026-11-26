"""Quién ejecuta la operación.

Sale del JWT ya validado y viaja dentro de cada comando y consulta. Con él, el dominio
decide los permisos sin saber que existen HTTP ni los tokens.
"""

from dataclasses import dataclass

from app.domain.constants.user_role import UserRole
from app.domain.exceptions.domain_exception import AccessDeniedException


@dataclass(frozen=True, slots=True)
class Actor:
    user_id: int
    username: str
    role: UserRole

    @property
    def is_admin(self) -> bool:
        return self.role is UserRole.ADMIN

    @property
    def can_read_all_gastos(self) -> bool:
        """El administrador y el revisor ven los gastos de todos."""
        return self.role in (UserRole.ADMIN, UserRole.REVIEWER)

    @property
    def can_write_gastos(self) -> bool:
        """El revisor audita, no registra: escribir gastos es de ADMIN y MEMBER."""
        return self.role in (UserRole.ADMIN, UserRole.MEMBER)

    def ensure_admin(self, accion: str) -> None:
        if not self.is_admin:
            raise AccessDeniedException(f"Solo un administrador puede {accion}")

    def ensure_can_write_gastos(self) -> None:
        if not self.can_write_gastos:
            raise AccessDeniedException(
                f"El rol {self.role.value} es de solo lectura: no puede registrar ni modificar gastos"
            )

    def ensure_can_read_reports(self) -> None:
        if not self.can_read_all_gastos:
            raise AccessDeniedException("Los reportes son para administradores y revisores")

    def is_self(self, user_id: int) -> bool:
        return self.user_id == user_id
