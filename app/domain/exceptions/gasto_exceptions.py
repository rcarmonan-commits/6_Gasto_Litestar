"""Reglas del gasto que se pueden romper."""

from app.domain.exceptions.domain_exception import InvalidValueException, NotFoundException


class InvalidGastoAmountException(InvalidValueException):
    code = "INVALID_GASTO_AMOUNT"


class InvalidGastoDateException(InvalidValueException):
    code = "INVALID_GASTO_DATE"


class InvalidGastoPlaceException(InvalidValueException):
    code = "INVALID_GASTO_PLACE"


class InvalidGastoDescriptionException(InvalidValueException):
    code = "INVALID_GASTO_DESCRIPTION"


class InvalidIvaRateException(InvalidValueException):
    code = "INVALID_IVA_RATE"


class GastoIvaInconsistencyException(InvalidValueException):
    """La regla central del caso: base + IVA tiene que dar el total."""

    code = "IVA_INCONSISTENTE"


class InvalidGastoOwnerException(InvalidValueException):
    """El gasto se quiere cargar a una cuenta que no existe o está inactiva."""

    code = "INVALID_GASTO_OWNER"


class GastoNotFoundException(NotFoundException):
    code = "GASTO_NOT_FOUND"

    def __init__(self, gasto_id: int) -> None:
        super().__init__(f"No existe un gasto con id {gasto_id}")
