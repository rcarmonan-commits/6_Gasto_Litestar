"""Casos de uso de cuentas y autenticación, con adaptadores en memoria."""

import pytest

from app.adapters.output.security.jwt_token_provider_adapter import JwtTokenProviderAdapter
from app.application.dto.command.user_commands import (
    CreateUserCommand,
    DeleteUserCommand,
    RegisterUserCommand,
    UpdateProfileCommand,
    UpdateUserCommand,
)
from app.application.dto.request.auth_requests import AuthenticateRequest, LoginRequest
from app.application.services.authenticate_service import AuthenticateService
from app.application.services.create_user_service import CreateUserService
from app.application.services.delete_user_service import DeleteUserService
from app.application.services.login_service import LoginService
from app.application.services.register_user_service import RegisterUserService
from app.application.services.update_profile_service import UpdateProfileService
from app.application.services.update_user_service import UpdateUserService
from app.domain.exceptions.domain_exception import AccessDeniedException, InvalidValueException
from app.domain.exceptions.user_exceptions import (
    InvalidCredentialsException,
    InvalidTokenException,
    LastAdminException,
    SelfDeletionException,
    UserAlreadyExistsException,
    UserHasGastosException,
)
from tests.application.test_gasto_services import _data


@pytest.fixture
def tokens():
    return JwtTokenProviderAdapter("secreto-de-pruebas-de-32-bytes-o-mas!!", "pruebas", 5)


def test_registro_publico_siempre_es_member(memoria):
    servicio = RegisterUserService(memoria.support, memoria.users, memoria.events)
    creado = servicio.execute(RegisterUserCommand("nueva", "Cuenta Nueva", "nueva@x.com", "Clave2026x"))
    assert creado.role == "MEMBER"
    assert not hasattr(creado, "password_hash")


def test_username_y_correo_unicos(memoria):
    servicio = RegisterUserService(memoria.support, memoria.users, memoria.events)
    with pytest.raises(UserAlreadyExistsException):
        servicio.execute(RegisterUserCommand("maria", "Otra", "otra@x.com", "Clave2026x"))
    with pytest.raises(UserAlreadyExistsException):
        servicio.execute(RegisterUserCommand("otra", "Otra", "maria@ejemplo.com", "Clave2026x"))


def test_crear_cuenta_exige_admin(memoria):
    servicio = CreateUserService(memoria.support, memoria.users, memoria.events)
    comando = CreateUserCommand(memoria.maria, "nuevo", "Nuevo", "nuevo@x.com", "Clave2026x", "ADMIN")
    with pytest.raises(AccessDeniedException):
        servicio.execute(comando)


def test_login_y_token(memoria, tokens):
    login = LoginService(memoria.users, memoria.users, memoria.hasher, tokens)
    respuesta = login.execute(LoginRequest("maria", "Clave2026x"))
    assert respuesta.token_type == "Bearer"
    actor = AuthenticateService(tokens, memoria.users).execute(AuthenticateRequest(respuesta.access_token))
    assert actor.username == "maria"
    # También se entra con el correo.
    assert login.execute(LoginRequest("MARIA@ejemplo.com", "Clave2026x")).user.username == "maria"


@pytest.mark.parametrize(("usuario", "clave"), [("maria", "Mala2026x"), ("nadie", "Clave2026x")])
def test_login_fallido_da_el_mismo_error(memoria, tokens, usuario, clave):
    login = LoginService(memoria.users, memoria.users, memoria.hasher, tokens)
    with pytest.raises(InvalidCredentialsException, match="Usuario o contraseña incorrectos"):
        login.execute(LoginRequest(usuario, clave))


def test_cuenta_inactiva_no_entra_y_su_token_viejo_deja_de_servir(memoria, tokens):
    login = LoginService(memoria.users, memoria.users, memoria.hasher, tokens)
    token = login.execute(LoginRequest("maria", "Clave2026x")).access_token
    UpdateUserService(memoria.support, memoria.users, memoria.users, memoria.users, memoria.events).execute(
        UpdateUserCommand(memoria.admin, memoria.maria.user_id, status="INACTIVE")
    )
    with pytest.raises(InvalidCredentialsException):
        login.execute(LoginRequest("maria", "Clave2026x"))
    with pytest.raises(InvalidTokenException):
        AuthenticateService(tokens, memoria.users).execute(AuthenticateRequest(token))


def test_token_alterado_o_ajeno_se_rechaza(memoria, tokens):
    token = tokens.issue(memoria.maria).token
    with pytest.raises(InvalidTokenException):
        AuthenticateService(tokens, memoria.users).execute(AuthenticateRequest(token[:-2] + "xx"))
    otro = JwtTokenProviderAdapter("otro-secreto-distinto-de-32-bytes-o-mas", "pruebas", 5)
    with pytest.raises(InvalidTokenException):
        AuthenticateService(tokens, memoria.users).execute(
            AuthenticateRequest(otro.issue(memoria.maria).token)
        )


def test_el_ultimo_admin_no_pierde_el_rol(memoria):
    servicio = UpdateUserService(memoria.support, memoria.users, memoria.users, memoria.users, memoria.events)
    otro_admin = memoria._cuenta("admin2", memoria.admin.role)
    # Con dos administradores, uno puede degradar al otro.
    servicio.execute(UpdateUserCommand(otro_admin, memoria.admin.user_id, role="MEMBER"))
    with pytest.raises(Exception) as error:
        servicio.execute(UpdateUserCommand(otro_admin, otro_admin.user_id, role="MEMBER"))
    assert "propio" in str(error.value)
    assert memoria.users.count_active_admins() == 1
    with pytest.raises(LastAdminException):
        DeleteUserService(
            memoria.users, memoria.users, memoria.users, memoria.gastos, memoria.events
        ).execute(DeleteUserCommand(memoria.revisor.__class__(99, "x", otro_admin.role), otro_admin.user_id))


def test_no_se_elimina_la_propia_cuenta_ni_una_con_gastos(memoria):
    from app.application.dto.command.gasto_commands import CreateGastoCommand
    from app.application.services.create_gasto_service import CreateGastoService
    from app.application.services.gasto_support import GastoOwnerResolver

    borrar = DeleteUserService(memoria.users, memoria.users, memoria.users, memoria.gastos, memoria.events)
    with pytest.raises(SelfDeletionException):
        borrar.execute(DeleteUserCommand(memoria.admin, memoria.admin.user_id))

    CreateGastoService(
        memoria.gastos, GastoOwnerResolver(memoria.users), memoria.cache, memoria.events
    ).execute(CreateGastoCommand(memoria.maria, _data()))
    with pytest.raises(UserHasGastosException):
        borrar.execute(DeleteUserCommand(memoria.admin, memoria.maria.user_id))
    borrar.execute(DeleteUserCommand(memoria.admin, memoria.carlos.user_id))
    assert memoria.users.find_by_id(memoria.carlos.user_id) is None


def test_cambiar_contrasena_pide_la_actual(memoria):
    servicio = UpdateProfileService(memoria.support, memoria.users, memoria.users, memoria.events)
    with pytest.raises(InvalidValueException):
        servicio.execute(
            UpdateProfileCommand(memoria.maria, current_password="mala", new_password="Nueva2026x")
        )
    servicio.execute(
        UpdateProfileCommand(memoria.maria, current_password="Clave2026x", new_password="Nueva2026x")
    )
    user = memoria.users.find_by_id(memoria.maria.user_id)
    assert memoria.hasher.verify("Nueva2026x", user.password_hash)
