"""Defensa contra SSRF (OWASP A10) para las llamadas salientes.

Si la URL de un servicio externo viene de configuración, alguien que la manipule podría
apuntarla a file:///etc/passwd o a la red interna del proveedor de nube. Aquí solo se
acepta https y un host que resuelva a direcciones públicas.
"""

import ipaddress
import socket
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler


class UnsafeUrlError(ValueError):
    pass


def ensure_public_https(url: str) -> str:
    partes = urlparse(url)
    if partes.scheme != "https":
        raise UnsafeUrlError(f"Solo se admiten URL https: {url!r}")
    if not partes.hostname:
        raise UnsafeUrlError(f"La URL no tiene host: {url!r}")
    try:
        direcciones = {info[4][0] for info in socket.getaddrinfo(partes.hostname, partes.port or 443)}
    except socket.gaierror as exc:
        raise UnsafeUrlError(f"No se pudo resolver {partes.hostname}") from exc
    for direccion in direcciones:
        ip = ipaddress.ip_address(direccion.split("%")[0])
        # Privadas, bucle local, enlace local (169.254.169.254 es la de metadatos de la nube)...
        if not ip.is_global:
            raise UnsafeUrlError(f"{partes.hostname} apunta a una dirección no pública ({ip})")
    return url


class NoRedirectHandler(HTTPRedirectHandler):
    """Una redirección podría llevar a un destino interno después de pasar el filtro."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001, ANN201
        raise UnsafeUrlError(f"Redirección bloqueada hacia {newurl}")
