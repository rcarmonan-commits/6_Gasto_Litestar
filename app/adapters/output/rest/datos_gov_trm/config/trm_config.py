"""Configuración del servicio externo de la TRM.

Fuente: conjunto "Tasa de Cambio Representativa del Mercado - Histórico" que la
Superintendencia Financiera publica en el portal de datos abiertos datos.gov.co.
Es una API pública, sin llave.
"""

from dataclasses import dataclass

DEFAULT_TRM_URL = "https://www.datos.gov.co/resource/32sa-8pi3.json"


@dataclass(frozen=True, slots=True)
class TrmConfig:
    url: str = DEFAULT_TRM_URL
    timeout_seconds: float = 5.0
    enabled: bool = True
