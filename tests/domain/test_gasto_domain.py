"""El agregado Gasto y su regla del IVA, sin framework ni base de datos."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.domain.constants.iva_rate import IvaRate
from app.domain.constants.user_role import UserRole
from app.domain.exceptions.domain_exception import AccessDeniedException
from app.domain.exceptions.gasto_exceptions import (
    GastoIvaInconsistencyException,
    InvalidGastoAmountException,
    InvalidGastoDateException,
    InvalidGastoPlaceException,
    InvalidIvaRateException,
)
from app.domain.models.gasto import Gasto, GastoAmounts
from app.domain.value_objects.actor import Actor
from app.domain.value_objects.gasto_date import GastoDate
from app.domain.value_objects.gasto_description import GastoDescription
from app.domain.value_objects.gasto_place import GastoPlace
from app.domain.value_objects.username import Username


class TestLiquidacionConTarifa:
    @pytest.mark.parametrize(
        ("tarifa", "iva", "total"),
        [
            (IvaRate.GENERAL, "19000.00", "119000.00"),
            (IvaRate.REDUCIDA, "5000.00", "105000.00"),
            (IvaRate.EXENTA, "0.00", "100000.00"),
        ],
    )
    def test_el_dominio_liquida_iva_y_total(self, tarifa, iva, total):
        importes = GastoAmounts.settle(valor_total_sin_iva=100000, tarifa_iva=tarifa)
        assert importes.iva.value == Decimal(iva)
        assert importes.con_iva.value == Decimal(total)
        assert importes.tarifa is tarifa

    def test_redondea_mitad_hacia_arriba(self):
        importes = GastoAmounts.settle(valor_total_sin_iva="10.50", tarifa_iva=IvaRate.GENERAL)
        assert importes.iva.value == Decimal("2.00")  # 1.995 -> 2.00
        assert importes.con_iva.value == Decimal("12.50")

    def test_si_mandan_un_total_distinto_a_la_tarifa_se_rechaza(self):
        with pytest.raises(GastoIvaInconsistencyException):
            GastoAmounts.settle(
                valor_total_sin_iva=100000, valor_total_con_iva=120000, tarifa_iva=IvaRate.GENERAL
            )


class TestImportesExplicitos:
    def test_totales_que_cuadran_se_aceptan(self):
        importes = GastoAmounts.settle(valor_total_sin_iva=50000, iva_total=9500, valor_total_con_iva=59500)
        assert importes.con_iva.value == Decimal("59500.00")
        assert importes.tarifa is None

    def test_totales_que_no_cuadran_se_rechazan(self):
        with pytest.raises(GastoIvaInconsistencyException, match="no cuadran"):
            GastoAmounts.settle(valor_total_sin_iva=100000, iva_total=19000, valor_total_con_iva=500000)

    def test_tolera_medio_centavo_de_redondeo(self):
        importes = GastoAmounts.settle(
            valor_total_sin_iva="100.004", iva_total="19.00", valor_total_con_iva="119.00"
        )
        assert importes.sin_iva.value + importes.iva.value == importes.con_iva.value

    def test_un_centavo_de_diferencia_ya_no_se_tolera(self):
        with pytest.raises(GastoIvaInconsistencyException):
            GastoAmounts.settle(valor_total_sin_iva="100.00", iva_total="19.00", valor_total_con_iva="119.01")

    def test_iva_por_encima_del_19_por_ciento_es_imposible(self):
        with pytest.raises(GastoIvaInconsistencyException, match="19"):
            GastoAmounts.settle(valor_total_sin_iva=100, iva_total=30, valor_total_con_iva=130)

    def test_sin_tarifa_ni_importes_completos_se_rechaza(self):
        with pytest.raises(InvalidGastoAmountException, match="tarifaIva"):
            GastoAmounts.settle(valor_total_sin_iva=100, iva_total=19)

    @pytest.mark.parametrize("base", [0, -5])
    def test_la_base_debe_ser_positiva(self, base):
        with pytest.raises(InvalidGastoAmountException):
            GastoAmounts.settle(valor_total_sin_iva=base, tarifa_iva=IvaRate.GENERAL)

    def test_float_no_arrastra_error_binario(self):
        # En float, 1.1 + 0.2 da 1.3000000000000003; con Decimal cuadra exacto.
        importes = GastoAmounts.settle(valor_total_sin_iva=1.1, iva_total=0.2, valor_total_con_iva=1.3)
        assert importes.con_iva.value == Decimal("1.30")


class TestObjetosDeValor:
    def test_fecha_futura_se_rechaza(self):
        hoy = date(2026, 11, 28)
        with pytest.raises(InvalidGastoDateException, match="futura"):
            GastoDate.of(hoy + timedelta(days=1), today=hoy)

    def test_fecha_muy_antigua_se_rechaza(self):
        with pytest.raises(InvalidGastoDateException):
            GastoDate.of(date(1999, 12, 31), today=date(2026, 11, 28))

    def test_lugar_se_normaliza_y_valida(self):
        assert GastoPlace.of("  Hotel   Caribe ").value == "Hotel Caribe"
        with pytest.raises(InvalidGastoPlaceException):
            GastoPlace.of("ab")

    def test_descripcion_vacia_queda_ausente(self):
        assert GastoDescription.of("   ").value is None

    def test_tarifa_inexistente(self):
        with pytest.raises(InvalidIvaRateException, match="GENERAL"):
            IvaRate.from_name("DOCE")


def _gasto(dueno: str) -> Gasto:
    return Gasto(
        id=1,
        fecha=GastoDate.reconstitute(date(2026, 11, 1)),
        importes=GastoAmounts.settle(valor_total_sin_iva=1000, tarifa_iva=IvaRate.GENERAL),
        nombre_usuario=Username.of(dueno),
        lugar=GastoPlace.of("Tienda"),
        descripcion=GastoDescription.of(None),
    )


class TestPermisosDelGasto:
    admin = Actor(1, "admin", UserRole.ADMIN)
    maria = Actor(2, "maria", UserRole.MEMBER)
    carlos = Actor(3, "carlos", UserRole.MEMBER)
    revisor = Actor(4, "revisor", UserRole.REVIEWER)

    def test_el_dueno_lee_y_modifica(self):
        gasto = _gasto("maria")
        gasto.ensure_readable_by(self.maria)
        gasto.ensure_modifiable_by(self.maria)

    def test_otro_member_no_lee_ni_modifica(self):
        gasto = _gasto("maria")
        with pytest.raises(AccessDeniedException):
            gasto.ensure_readable_by(self.carlos)
        with pytest.raises(AccessDeniedException):
            gasto.ensure_modifiable_by(self.carlos)

    def test_el_revisor_lee_pero_no_modifica(self):
        gasto = _gasto("maria")
        gasto.ensure_readable_by(self.revisor)
        with pytest.raises(AccessDeniedException, match="solo lectura"):
            gasto.ensure_modifiable_by(self.revisor)

    def test_solo_el_admin_elimina(self):
        Gasto.ensure_deletable_by(self.admin)
        for actor in (self.maria, self.revisor):
            with pytest.raises(AccessDeniedException):
                Gasto.ensure_deletable_by(actor)

    def test_tarifa_efectiva(self):
        assert _gasto("maria").tarifa_efectiva == Decimal("19.00")
