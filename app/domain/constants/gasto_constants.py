"""Límites del negocio para un gasto."""

from datetime import date
from decimal import Decimal

# Medio centavo: absorbe el redondeo que trae el cliente, nada más.
TOLERANCIA_IVA = Decimal("0.005")

# Tope de un importe: cabe en DECIMAL(14,2) de la base de datos.
VALOR_MAXIMO = Decimal("999999999999.99")

# La tarifa más alta de la ley. Un IVA por encima de ella no es posible.
TARIFA_MAXIMA = Decimal("0.19")

FECHA_MINIMA = date(2000, 1, 1)

LUGAR_MIN = 3
LUGAR_MAX = 120
DESCRIPCION_MAX = 500
