"""AQUÍ SE APLICAN LOS PERMISOS POR ROL, a nivel de ruta.

Un guard se ejecuta después de autenticar y antes del controlador. Si el rol no
alcanza, responde 403 sin tocar el caso de uso.

Es la primera de dos barreras. La segunda está en el dominio (Actor y Gasto), que
decide las reglas finas, como "un MEMBER solo modifica sus propios gastos".
"""

from collections.abc import Callable

from litestar.connection import ASGIConnection
from litestar.exceptions import PermissionDeniedException
from litestar.handlers.base import BaseRouteHandler

from app.domain.constants.user_role import UserRole

Guard = Callable[[ASGIConnection, BaseRouteHandler], None]


def requires_roles(*roles: UserRole) -> Guard:
    permitidos = {r.value for r in roles}

    def guard(connection: ASGIConnection, _handler: BaseRouteHandler) -> None:
        actor = connection.user
        if actor is None or actor.role.value not in permitidos:
            raise PermissionDeniedException(
                f"Esta operación requiere el rol {' o '.join(sorted(permitidos))}; "
                f"tu rol es {actor.role.value if actor else 'desconocido'}"
            )

    return guard


solo_admin = requires_roles(UserRole.ADMIN)
admin_o_revisor = requires_roles(UserRole.ADMIN, UserRole.REVIEWER)
puede_escribir_gastos = requires_roles(UserRole.ADMIN, UserRole.MEMBER)
