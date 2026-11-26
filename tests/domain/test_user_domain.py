"""Objetos de valor y modelo de las cuentas."""

import pytest

from app.domain.constants.user_role import UserRole
from app.domain.exceptions.domain_exception import InvalidValueException
from app.domain.exceptions.user_exceptions import (
    InvalidEmailException,
    InvalidRoleException,
    InvalidUsernameException,
    WeakPasswordException,
)
from app.domain.models.gasto_search_criteria import GastoSearchCriteria, PageRequest
from app.domain.value_objects.email_address import EmailAddress
from app.domain.value_objects.plain_password import PlainPassword
from app.domain.value_objects.username import Username


@pytest.mark.parametrize("valido", ["ana", "maria.demo", "user_01", "a-b-c"])
def test_username_valido(valido):
    assert Username.of(valido).value == valido


def test_username_se_normaliza_a_minusculas():
    assert Username.of("  Maria.Demo ").value == "maria.demo"


@pytest.mark.parametrize("invalido", ["ab", ".ana", "ana.", "con espacio", "ñandú", "x" * 41])
def test_username_invalido(invalido):
    with pytest.raises(InvalidUsernameException):
        Username.of(invalido)


def test_email():
    assert EmailAddress.of("Ana@Ejemplo.COM").value == "ana@ejemplo.com"
    with pytest.raises(InvalidEmailException):
        EmailAddress.of("sin-arroba")


@pytest.mark.parametrize("debil", ["corta1", "solamenteletras", "1234567890"])
def test_politica_de_contrasena(debil):
    with pytest.raises(WeakPasswordException):
        PlainPassword.of(debil)


def test_la_contrasena_no_aparece_al_imprimir():
    assert "Secreta2026" not in repr(PlainPassword.of("Secreta2026"))


def test_rol_inexistente():
    with pytest.raises(InvalidRoleException):
        UserRole.from_name("SUPERUSUARIO")


def test_criterios_con_rangos_al_reves():
    from datetime import date

    with pytest.raises(InvalidValueException):
        GastoSearchCriteria(fecha_desde=date(2026, 5, 1), fecha_hasta=date(2026, 4, 1))


def test_paginacion_fuera_de_rango():
    with pytest.raises(InvalidValueException):
        PageRequest(page=0)
    with pytest.raises(InvalidValueException):
        PageRequest(size=101)
