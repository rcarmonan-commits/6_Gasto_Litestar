"""Adaptadores de correo.

Render en su plan gratis bloquea los puertos SMTP de salida (25, 465 y 587). Por eso el
correo real sale por una pasarela HTTPS en el puerto 443, como en los ejercicios
anteriores. Si no hay pasarela configurada, el correo se registra en el log y el resto
del sistema sigue igual.
"""

import json
import logging
from urllib.request import Request, build_opener

from app.common.helpers.safe_url import NoRedirectHandler, ensure_public_https
from app.domain.ports.output.infrastructure_ports import EmailMessage

log = logging.getLogger(__name__)


class LoggingEmailSenderAdapter:
    def send(self, message: EmailMessage) -> None:
        log.info("Correo (sin pasarela configurada) para %s: %s", message.to, message.subject)


class HttpsGatewayEmailSenderAdapter:
    """Envía el correo a una pasarela HTTPS (por ejemplo un webhook de Apps Script)."""

    def __init__(self, url: str, api_key: str, timeout_seconds: float = 5.0) -> None:
        self._url = url
        self._api_key = api_key
        self._timeout = timeout_seconds
        self._opener = build_opener(NoRedirectHandler)

    def send(self, message: EmailMessage) -> None:
        ensure_public_https(self._url)
        cuerpo = json.dumps(
            {"key": self._api_key, "to": message.to, "subject": message.subject, "body": message.body}
        ).encode("utf-8")
        peticion = Request(
            self._url,
            data=cuerpo,
            method="POST",
            headers={"Content-Type": "application/json", "User-Agent": "gastos-litestar"},
        )
        with self._opener.open(peticion, timeout=self._timeout) as respuesta:
            if respuesta.status >= 300:
                raise RuntimeError(f"La pasarela de correo respondió {respuesta.status}")
        log.info("Correo enviado a %s", message.to)
