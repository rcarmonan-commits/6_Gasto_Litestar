"""Cabeceras de seguridad en todas las respuestas (OWASP A05, mala configuración)."""

from litestar.datastructures import MutableScopeHeaders
from litestar.types import ASGIApp, Message, Receive, Scope, Send

# La API solo devuelve JSON: no necesita cargar nada.
_CSP_API = "default-src 'none'; frame-ancestors 'none'"
# Swagger UI sí carga su JavaScript y su CSS desde un CDN.
_CSP_DOCS = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "img-src 'self' data: https:; "
    "connect-src 'self'; "
    "frame-ancestors 'none'"
)


def security_headers_middleware_factory(hsts: bool):  # noqa: ANN201
    def middleware(app: ASGIApp) -> ASGIApp:
        async def wrapped(scope: Scope, receive: Receive, send: Send) -> None:
            if scope["type"] != "http":
                await app(scope, receive, send)
                return
            es_docs = scope["path"].startswith(("/docs", "/schema"))

            async def send_with_headers(message: Message) -> None:
                if message["type"] == "http.response.start":
                    headers = MutableScopeHeaders.from_message(message)
                    headers["X-Content-Type-Options"] = "nosniff"
                    headers["X-Frame-Options"] = "DENY"
                    headers["Referrer-Policy"] = "no-referrer"
                    headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
                    headers["Content-Security-Policy"] = _CSP_DOCS if es_docs else _CSP_API
                    if not es_docs:
                        headers["Cache-Control"] = "no-store"
                    if hsts:
                        headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
                await send(message)

            await app(scope, receive, send_with_headers)

        return wrapped

    return middleware
