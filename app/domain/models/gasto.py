"""Agregado Gasto: el corazón del Ejercicio 6.

Es un modelo rico, no un contenedor de datos. Custodia la regla que le da sentido al
negocio:

    valorTotalSinIVA + ivaTotal = valorTotalConIVA   (con medio centavo de tolerancia)

La regla se aplica al construir el objeto, así que no puede existir en memoria un
gasto descuadrado. Ni los servicios ni la base de datos tienen que revalidarla: si el
objeto existe, cuadra.
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from app.common.helpers.money import to_decimal, to_money
from app.domain.constants.gasto_constants import TARIFA_MAXIMA, TOLERANCIA_IVA
from app.domain.constants.iva_rate import IvaRate
from app.domain.exceptions.domain_exception import AccessDeniedException
from app.domain.exceptions.gasto_exceptions import (
    GastoIvaInconsistencyException,
    InvalidGastoAmountException,
)
from app.domain.value_objects.actor import Actor
from app.domain.value_objects.gasto_amount import GastoAmount
from app.domain.value_objects.gasto_date import GastoDate
from app.domain.value_objects.gasto_description import GastoDescription
from app.domain.value_objects.gasto_place import GastoPlace
from app.domain.value_objects.username import Username


@dataclass(frozen=True, slots=True)
class GastoAmounts:
    """Los tres importes, ya liquidados y cuadrados entre sí."""

    sin_iva: GastoAmount
    iva: GastoAmount
    con_iva: GastoAmount
    tarifa: IvaRate | None

    @classmethod
    def settle(
        cls,
        *,
        valor_total_sin_iva: object,
        iva_total: object | None = None,
        valor_total_con_iva: object | None = None,
        tarifa_iva: IvaRate | None = None,
    ) -> "GastoAmounts":
        """Liquida los importes por uno de dos caminos.

        Con tarifa: el dominio calcula el IVA y el total, así cuadran por construcción.
        Sin tarifa: el cliente manda los tres valores y aquí se verifica que cuadren.
        """
        base = GastoAmount.of(valor_total_sin_iva, "valorTotalSinIVA")
        if base.value <= 0:
            raise InvalidGastoAmountException("valorTotalSinIVA debe ser mayor que cero")

        if tarifa_iva is not None:
            iva = to_money(base.value * tarifa_iva.factor)
            total = base.value + iva
            # Si además mandaron el IVA o el total, tienen que coincidir con lo liquidado.
            _ensure_matches(iva_total, iva, "ivaTotal", tarifa_iva)
            _ensure_matches(valor_total_con_iva, total, "valorTotalConIVA", tarifa_iva)
            return cls(base, GastoAmount(iva), GastoAmount(total), tarifa_iva)

        if iva_total is None or valor_total_con_iva is None:
            raise InvalidGastoAmountException(
                "Envía tarifaIva para que el sistema liquide el IVA, o envía ivaTotal y valorTotalConIVA"
            )
        iva = GastoAmount.of(iva_total, "ivaTotal")
        total = GastoAmount.of(valor_total_con_iva, "valorTotalConIVA")

        # La comparación se hace con los valores tal como llegaron, antes de redondear.
        diferencia = to_decimal(valor_total_sin_iva) + to_decimal(iva_total) - to_decimal(valor_total_con_iva)
        if abs(diferencia) > TOLERANCIA_IVA:
            raise GastoIvaInconsistencyException(
                f"Los totales no cuadran: {base.value} + {iva.value} = "
                f"{base.value + iva.value}, pero valorTotalConIVA es {total.value}"
            )
        if iva.value > to_money(base.value * TARIFA_MAXIMA):
            raise GastoIvaInconsistencyException(
                f"El IVA ({iva.value}) supera la tarifa general del 19 % sobre la base "
                f"({to_money(base.value * TARIFA_MAXIMA)})"
            )
        # Se guarda el total recalculado desde los valores redondeados, para que en la
        # base la suma dé exacta al centavo.
        return cls(base, iva, GastoAmount(base.value + iva.value), None)


def _ensure_matches(enviado: object | None, liquidado: Decimal, campo: str, tarifa: IvaRate) -> None:
    if enviado is None:
        return
    try:
        valor = to_decimal(enviado)
    except ValueError as exc:
        raise InvalidGastoAmountException(f"{campo}: '{enviado}' no es un valor numérico") from exc
    if abs(valor - liquidado) > TOLERANCIA_IVA:
        raise GastoIvaInconsistencyException(
            f"Con la tarifa {tarifa.value} ({tarifa.percentage} %) {campo} debe ser "
            f"{liquidado}, pero llegó {valor}"
        )


@dataclass(slots=True)
class Gasto:
    id: int | None
    fecha: GastoDate
    importes: GastoAmounts
    nombre_usuario: Username
    lugar: GastoPlace
    descripcion: GastoDescription
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @classmethod
    def register(
        cls,
        *,
        fecha: GastoDate,
        importes: GastoAmounts,
        nombre_usuario: Username,
        lugar: GastoPlace,
        descripcion: GastoDescription,
    ) -> "Gasto":
        return cls(
            id=None,
            fecha=fecha,
            importes=importes,
            nombre_usuario=nombre_usuario,
            lugar=lugar,
            descripcion=descripcion,
        )

    # --- Accesos cómodos a los atributos que pide el ejercicio -------------------

    @property
    def valor_total_sin_iva(self) -> Decimal:
        return self.importes.sin_iva.value

    @property
    def iva_total(self) -> Decimal:
        return self.importes.iva.value

    @property
    def valor_total_con_iva(self) -> Decimal:
        return self.importes.con_iva.value

    @property
    def tarifa_iva(self) -> IvaRate | None:
        return self.importes.tarifa

    @property
    def tarifa_efectiva(self) -> Decimal:
        """Porcentaje real de IVA del gasto, útil cuando la factura mezcla tarifas."""
        return to_money(self.iva_total * 100 / self.valor_total_sin_iva)

    # --- Comportamiento ----------------------------------------------------------

    def update(
        self,
        *,
        fecha: GastoDate,
        importes: GastoAmounts,
        lugar: GastoPlace,
        descripcion: GastoDescription,
    ) -> None:
        self.fecha = fecha
        self.importes = importes
        self.lugar = lugar
        self.descripcion = descripcion

    def reassign_to(self, nuevo_dueno: Username) -> None:
        self.nombre_usuario = nuevo_dueno

    def belongs_to(self, username: str) -> bool:
        return self.nombre_usuario.value == username

    def ensure_readable_by(self, actor: Actor) -> None:
        """Lo ve su dueño; el administrador y el revisor ven todos."""
        if actor.can_read_all_gastos or self.belongs_to(actor.username):
            return
        raise AccessDeniedException(
            f"El gasto {self.id} pertenece a otra cuenta: solo su dueño, un revisor o un "
            "administrador pueden verlo"
        )

    def ensure_modifiable_by(self, actor: Actor) -> None:
        """Lo modifica su dueño si es MEMBER, o cualquier administrador."""
        actor.ensure_can_write_gastos()
        if actor.is_admin or self.belongs_to(actor.username):
            return
        raise AccessDeniedException(
            f"El gasto {self.id} pertenece a otra cuenta: solo su dueño o un administrador pueden modificarlo"
        )

    @staticmethod
    def ensure_deletable_by(actor: Actor) -> None:
        """Borrar un registro contable es decisión del administrador, nadie más."""
        actor.ensure_admin("eliminar gastos")

    def occurred_on(self) -> date:
        return self.fecha.value
