"""Convierte el JWT de cada petición en el actor que la hace.

La firma del token no basta. Si a alguien le quitaron el rol de administrador o le
desactivaron la cuenta, su token viejo sigue firmado; por eso aquí se vuelve a leer la
cuenta y se usa su rol ACTUAL, no el que traía el token.
"""

from app.application.dto.request.auth_requests import AuthenticateRequest
from app.domain.exceptions.user_exceptions import InvalidTokenException
from app.domain.ports.output.token_provider_port import TokenProviderPort
from app.domain.ports.output.user_persistence_ports import GetUserByIdPort
from app.domain.value_objects.actor import Actor


class AuthenticateService:
    def __init__(self, tokens: TokenProviderPort, by_id: GetUserByIdPort) -> None:
        self._tokens = tokens
        self._by_id = by_id

    def execute(self, request: AuthenticateRequest) -> Actor:
        reclamado = self._tokens.verify(request.token)
        user = self._by_id.find_by_id(reclamado.user_id)
        if user is None or user.username.value != reclamado.username:
            raise InvalidTokenException("La cuenta de este token ya no existe")
        if not user.is_active:
            raise InvalidTokenException("La cuenta de este token está inactiva")
        return user.as_actor()
