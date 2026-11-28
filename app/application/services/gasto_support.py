"""Piezas que comparten los servicios de gastos."""

from app.domain.exceptions.domain_exception import AccessDeniedException
from app.domain.exceptions.gasto_exceptions import InvalidGastoOwnerException
from app.domain.ports.output.infrastructure_ports import CachePort
from app.domain.ports.output.user_persistence_ports import GetUserByUsernamePort
from app.domain.value_objects.actor import Actor
from app.domain.value_objects.username import Username

# Prefijo de todo lo que se cachea sobre gastos. Cualquier escritura lo invalida
# completo, así que un listado o un reporte nunca muestra datos viejos.
GASTOS_CACHE_PREFIX = "gastos:"


class GastoOwnerResolver:
    """Decide a qué cuenta se carga un gasto y verifica que esa cuenta pueda recibirlo."""

    def __init__(self, by_username: GetUserByUsernamePort) -> None:
        self._by_username = by_username

    def resolve(self, actor: Actor, solicitado: str | None) -> Username:
        if not solicitado or not solicitado.strip():
            return Username.of(actor.username)

        dueno = Username.of(solicitado)
        # Un MEMBER solo carga gastos a su propia cuenta; el administrador, a cualquiera.
        if dueno.value != actor.username and not actor.is_admin:
            raise AccessDeniedException(
                "Solo un administrador puede registrar o reasignar gastos a otra cuenta"
            )
        cuenta = self._by_username.find_by_username(dueno.value)
        if cuenta is None:
            raise InvalidGastoOwnerException(f"La cuenta '{dueno.value}' no existe")
        if not cuenta.is_active:
            raise InvalidGastoOwnerException(f"La cuenta '{dueno.value}' está inactiva")
        return dueno


def invalidate_gastos_cache(cache: CachePort) -> None:
    cache.evict_prefix(GASTOS_CACHE_PREFIX)
