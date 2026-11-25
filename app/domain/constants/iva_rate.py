"""Tarifas de IVA vigentes en Colombia.

Es una enumeración y no un número suelto: el dominio solo puede expresar tarifas que
la ley reconoce. Un 12 % no es un caso de negocio, es un dato inválido.
"""

from decimal import Decimal
from enum import StrEnum

from app.domain.exceptions.gasto_exceptions import InvalidIvaRateException


class IvaRate(StrEnum):
    GENERAL = "GENERAL"
    REDUCIDA = "REDUCIDA"
    EXENTA = "EXENTA"

    @property
    def percentage(self) -> Decimal:
        return _PERCENTAGES[self]

    @property
    def factor(self) -> Decimal:
        """Multiplicador de la base: 0.19 para la tarifa general."""
        return self.percentage / Decimal(100)

    @classmethod
    def from_name(cls, value: str) -> "IvaRate":
        try:
            return cls(value.strip().upper())
        except (ValueError, AttributeError) as exc:
            legales = ", ".join(rate.value for rate in cls)
            raise InvalidIvaRateException(
                f"La tarifa de IVA '{value}' no existe. Usa una de estas: {legales}"
            ) from exc


_PERCENTAGES = {
    IvaRate.GENERAL: Decimal("19.00"),
    IvaRate.REDUCIDA: Decimal("5.00"),
    IvaRate.EXENTA: Decimal("0.00"),
}
