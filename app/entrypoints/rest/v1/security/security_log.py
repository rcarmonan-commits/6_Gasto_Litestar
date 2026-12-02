"""Registro de eventos de seguridad (OWASP A09: fallas de registro y monitoreo).

Deja rastro de logins fallidos, bloqueos por fuerza bruta y accesos rechazados, con el
origen y la cuenta. Así un ataque se ve en los logs de Render en vez de pasar inadvertido.

Nunca se registran contraseñas ni tokens. Y todo texto que venga del usuario se limpia
de saltos de línea: sin eso, alguien podría escribir un usuario como
"x\\n2026-11-28 INFO login correcto admin" y falsificar una línea del log.
"""

import logging

from litestar.connection import ASGIConnection

from app.entrypoints.rest.v1.security.client_ip import client_ip

log = logging.getLogger("app.seguridad")


def clean(value: object, limit: int = 80) -> str:
    texto = str(value).replace("\r", " ").replace("\n", " ").replace("\t", " ")
    return texto[:limit]


def _origen(connection: ASGIConnection) -> str:
    try:
        confiar = connection.app.state.container.settings.trust_proxy_headers
    except AttributeError:
        confiar = False
    return clean(client_ip(connection, confiar), 45)


def login_failed(connection: ASGIConnection, usuario: str) -> None:
    log.warning("LOGIN_FALLIDO usuario=%s origen=%s", clean(usuario), _origen(connection))


def login_blocked(connection: ASGIConnection, usuario: str) -> None:
    log.warning("LOGIN_BLOQUEADO usuario=%s origen=%s", clean(usuario), _origen(connection))


def login_ok(connection: ASGIConnection, usuario: str) -> None:
    log.info("LOGIN_CORRECTO usuario=%s origen=%s", clean(usuario), _origen(connection))


def access_rejected(connection: ASGIConnection, status: int, motivo: str) -> None:
    actor = connection.scope.get("user")
    quien = getattr(actor, "username", "anonimo")
    log.warning(
        "ACCESO_RECHAZADO status=%s %s %s actor=%s origen=%s motivo=%s",
        status,
        connection.scope.get("method", ""),
        clean(connection.url.path, 120),
        clean(quien),
        _origen(connection),
        clean(motivo, 160),
    )
