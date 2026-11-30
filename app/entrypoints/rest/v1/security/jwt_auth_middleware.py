"""AQUÍ SE VALIDA EL JWT.

Este middleware corre antes de cada ruta protegida. Lee la cabecera
`Authorization: Bearer <token>`, le pide al caso de uso AuthenticateUseCase que lo
valide (firma, vencimiento, cuenta activa) y deja el actor en `request.user`.

Si falta el token o no sirve, la petición muere aquí con 401 y nunca llega al
controlador. Las rutas públicas (login, registro, catálogos, salud y Swagger) se marcan
con `exclude_from_auth` y este middleware las deja pasar.
"""

from litestar.connection import ASGIConnection
from litestar.exceptions import NotAuthorizedException
from litestar.middleware.authentication import (
    AbstractAuthenticationMiddleware,
    AuthenticationResult,
)

from app.application.dto.request.auth_requests import AuthenticateRequest
from app.domain.exceptions.domain_exception import AuthenticationException

BEARER = "bearer "


class JwtAuthMiddleware(AbstractAuthenticationMiddleware):
    async def authenticate_request(self, connection: ASGIConnection) -> AuthenticationResult:
        cabecera = connection.headers.get("authorization", "")
        if not cabecera.lower().startswith(BEARER):
            raise NotAuthorizedException(
                "Falta el token. Envía la cabecera Authorization: Bearer <token> "
                "(se obtiene en POST /api/v1/auth/login)"
            )
        token = cabecera[len(BEARER) :].strip()

        container = connection.app.state.container
        try:
            actor = container.authenticate.execute(AuthenticateRequest(token=token))
        except AuthenticationException as exc:
            raise NotAuthorizedException(exc.message) from exc
        return AuthenticationResult(user=actor, auth=token)
