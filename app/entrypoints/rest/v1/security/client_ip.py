"""Origen real de una petición.

En Render la app está detrás de un proxy: la IP que ve la conexión es la del proxy, y la
del cliente llega en X-Forwarded-For. Esa cabecera solo se cree cuando se configura que
hay un proxy de confianza; si no, cualquiera la falsificaría para saltarse el límite.
"""

from litestar.connection import ASGIConnection


def client_ip(connection: ASGIConnection, trust_proxy: bool) -> str:
    if trust_proxy:
        reenviada = connection.headers.get("x-forwarded-for", "")
        if reenviada:
            return reenviada.split(",")[0].strip()
    cliente = connection.client
    return cliente.host if cliente else "desconocido"
