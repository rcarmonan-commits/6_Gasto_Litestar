"""Importe de un gasto, en pesos con dos decimales."""

from dataclasses import dataclass
from decimal import Decimal

from app.common.helpers.money import to_money
from app.domain.constants.gasto_constants import VALOR_MAXIMO
from app.domain.exceptions.gasto_exceptions import InvalidGastoAmountException


@dataclass(frozen=True, slots=True)
class GastoAmount:
    value: Decimal

    def __post_init__(self) -> None:
        if self.value < 0:
            raise InvalidGastoAmountException("Un importe no puede ser negativo")
        if self.value > VALOR_MAXIMO:
            raise InvalidGastoAmountException(f"Un importe no puede superar {VALOR_MAXIMO}")

    @classmethod
    def of(cls, raw: object, field: str) -> "GastoAmount":
        """Construye el importe y, si falla, dice cuál de los tres campos fue."""
        try:
            value = to_money(raw)
        except ValueError as exc:
            raise InvalidGastoAmountException(f"{field}: '{raw}' no es un valor numérico") from exc
        try:
            return cls(value)
        except InvalidGastoAmountException as exc:
            raise InvalidGastoAmountException(f"{field}: {exc.message}") from exc
