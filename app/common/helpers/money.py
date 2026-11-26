"""Utilidades de dinero compartidas por todas las capas.

La plata nunca se maneja con float: 0.1 + 0.2 no da 0.3 en binario, y eso termina
descuadrando la regla del IVA. Todo importe pasa por Decimal con dos decimales.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENTAVO = Decimal("0.01")


def to_decimal(value: object) -> Decimal:
    """Convierte un número de cualquier origen a Decimal exacto, sin redondear."""
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):
        raise ValueError(f"'{value}' no es un valor monetario")
    if isinstance(value, float):
        # Pasar por str evita heredar el error de representación binaria del float.
        value = repr(value)
    try:
        result = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"'{value}' no es un valor monetario") from exc
    if not result.is_finite():
        raise ValueError(f"'{value}' no es un valor monetario")
    return result


def to_money(value: object) -> Decimal:
    """Deja el valor en pesos con dos decimales, redondeando la mitad hacia arriba."""
    return to_decimal(value).quantize(CENTAVO, rounding=ROUND_HALF_UP)
