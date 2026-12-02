"""Traduce las excepciones a respuestas HTTP con un formato único.

El dominio lanza excepciones de negocio sin saber de HTTP; aquí se decide el código:

    InvalidValueException   -> 422  (dato bien formado que el negocio no admite)
    NotFoundException       -> 404
    ConflictException       -> 409
    AccessDeniedException   -> 403
    AuthenticationException -> 401
    TooManyAttempts         -> 429
    JSON mal formado        -> 400

Un error inesperado responde 500 con un mensaje genérico: la traza se queda en el log
del servidor y nunca viaja al cliente.
"""

import logging
from http import HTTPStatus

from litestar import Request, Response
from litestar.exceptions import HTTPException, ValidationException

from app.common.formats.date_formats import format_instant
from app.common.helpers.clock import now_utc
from app.domain.exceptions.domain_exception import (
    AccessDeniedException,
    AuthenticationException,
    ConflictException,
    DomainException,
    InvalidValueException,
    NotFoundException,
)
from app.domain.exceptions.user_exceptions import InvalidCredentialsException
from app.entrypoints.rest.v1.security import security_log
from app.entrypoints.rest.v1.security.login_rate_limiter import TooManyAttemptsException

log = logging.getLogger(__name__)

_STATUS_POR_FAMILIA: tuple[tuple[type[DomainException], int], ...] = (
    (TooManyAttemptsException, 429),
    (InvalidValueException, 422),
    (NotFoundException, 404),
    (ConflictException, 409),
    (AccessDeniedException, 403),
    (AuthenticationException, 401),
)

_CODIGO_HTTP = {
    400: "BAD_REQUEST",
    401: "UNAUTHENTICATED",
    403: "ACCESS_DENIED",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    422: "INVALID_VALUE",
    429: "TOO_MANY_ATTEMPTS",
    500: "INTERNAL_ERROR",
}


def _body(request: Request, status: int, codigo: str, mensaje: str, detalles=None) -> dict:  # noqa: ANN001
    cuerpo = {
        "status": status,
        "error": HTTPStatus(status).phrase,
        "codigo": codigo,
        "mensaje": mensaje,
        "ruta": request.url.path,
        "fecha": format_instant(now_utc()),
    }
    if detalles:
        cuerpo["detalles"] = detalles
    return cuerpo


def domain_exception_handler(request: Request, exc: DomainException) -> Response:
    status = next((s for familia, s in _STATUS_POR_FAMILIA if isinstance(exc, familia)), 400)
    headers = {}
    if isinstance(exc, TooManyAttemptsException):
        headers["Retry-After"] = str(exc.retry_after)
    if isinstance(exc, AuthenticationException):
        headers["WWW-Authenticate"] = "Bearer"
    # El login fallido y el bloqueo ya quedan registrados en el controlador de autenticación.
    if status in (401, 403) and not isinstance(exc, (InvalidCredentialsException, TooManyAttemptsException)):
        security_log.access_rejected(request, status, exc.message)
    return Response(_body(request, status, exc.code, exc.message), status_code=status, headers=headers)


def validation_exception_handler(request: Request, exc: ValidationException) -> Response:
    detalles = []
    for item in exc.extra if isinstance(exc.extra, list) else []:
        if isinstance(item, dict):
            detalles.append({"campo": item.get("key") or item.get("source"), "mensaje": item.get("message")})
    return Response(
        _body(request, 400, "BAD_REQUEST", "La petición tiene datos con formato inválido", detalles),
        status_code=400,
    )


def http_exception_handler(request: Request, exc: HTTPException) -> Response:
    status = exc.status_code
    headers = dict(exc.headers or {})
    if status == 401:
        headers.setdefault("WWW-Authenticate", "Bearer")
    if status in (401, 403):
        security_log.access_rejected(request, status, exc.detail)
    return Response(
        _body(request, status, _CODIGO_HTTP.get(status, "HTTP_ERROR"), exc.detail),
        status_code=status,
        headers=headers,
    )


def unexpected_exception_handler(request: Request, exc: Exception) -> Response:
    log.exception("Error no controlado en %s %s", request.method, request.url.path)
    return Response(
        _body(request, 500, "INTERNAL_ERROR", "Ocurrió un error inesperado. Intenta de nuevo"),
        status_code=500,
    )


EXCEPTION_HANDLERS = {
    DomainException: domain_exception_handler,
    ValidationException: validation_exception_handler,
    HTTPException: http_exception_handler,
    Exception: unexpected_exception_handler,
}
