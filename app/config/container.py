"""Composition root: el único lugar donde se conectan los puertos con sus adaptadores.

Principio de inversión de dependencias (la D de SOLID): los servicios piden puertos
(abstracciones) en su constructor y aquí se les entrega la implementación concreta.
Cambiar MySQL por otra cosa, o la caché en memoria por Redis, es cambiar una línea de
este archivo; ningún caso de uso se entera.
"""

from dataclasses import dataclass

from sqlalchemy import Engine

from app.adapters.output.cache.in_memory_cache_adapter import InMemoryCacheAdapter
from app.adapters.output.email.email_sender_adapters import (
    HttpsGatewayEmailSenderAdapter,
    LoggingEmailSenderAdapter,
)
from app.adapters.output.persistence.sql.mysql.adapter.gasto_persistence_adapter import (
    GastoPersistenceAdapter,
)
from app.adapters.output.persistence.sql.mysql.adapter.user_persistence_adapter import (
    UserPersistenceAdapter,
)
from app.adapters.output.persistence.sql.mysql.config.database_config import (
    build_engine,
    build_session_factory,
)
from app.adapters.output.queue.in_memory_event_publisher_adapter import (
    InMemoryEventPublisherAdapter,
)
from app.adapters.output.rest.datos_gov_trm.adapter.trm_rest_adapter import TrmRestAdapter
from app.adapters.output.rest.datos_gov_trm.config.trm_config import TrmConfig
from app.adapters.output.security.bcrypt_password_hasher_adapter import (
    BcryptPasswordHasherAdapter,
)
from app.adapters.output.security.jwt_token_provider_adapter import JwtTokenProviderAdapter
from app.application.services.authenticate_service import AuthenticateService
from app.application.services.convert_gasto_to_usd_service import ConvertGastoToUsdService
from app.application.services.create_gasto_service import CreateGastoService
from app.application.services.create_user_service import CreateUserService
from app.application.services.delete_gasto_service import DeleteGastoService
from app.application.services.delete_user_service import DeleteUserService
from app.application.services.gasto_report_service import GastoReportService
from app.application.services.gasto_support import GastoOwnerResolver
from app.application.services.get_all_gastos_service import GetAllGastosService
from app.application.services.get_all_users_service import GetAllUsersService
from app.application.services.get_catalogs_service import GetCatalogsService
from app.application.services.get_gasto_by_id_service import GetGastoByIdService
from app.application.services.get_profile_service import GetProfileService
from app.application.services.get_recent_events_service import GetRecentEventsService
from app.application.services.get_user_by_id_service import GetUserByIdService
from app.application.services.login_service import LoginService
from app.application.services.register_user_service import RegisterUserService
from app.application.services.update_gasto_service import UpdateGastoService
from app.application.services.update_profile_service import UpdateProfileService
from app.application.services.update_user_service import UpdateUserService
from app.application.services.user_account_support import UserAccountSupport
from app.application.services.welcome_email_handler import WelcomeEmailHandler
from app.config.settings import Settings
from app.domain.events.domain_events import UserCreated


@dataclass
class Container:
    settings: Settings
    engine: Engine
    users: UserPersistenceAdapter
    gastos: GastoPersistenceAdapter
    events: InMemoryEventPublisherAdapter
    account_support: UserAccountSupport
    # Puertos de entrada, ya implementados
    login: LoginService
    authenticate: AuthenticateService
    register_user: RegisterUserService
    get_profile: GetProfileService
    update_profile: UpdateProfileService
    create_user: CreateUserService
    get_user_by_id: GetUserByIdService
    get_all_users: GetAllUsersService
    update_user: UpdateUserService
    delete_user: DeleteUserService
    create_gasto: CreateGastoService
    get_gasto_by_id: GetGastoByIdService
    get_all_gastos: GetAllGastosService
    update_gasto: UpdateGastoService
    delete_gasto: DeleteGastoService
    convert_gasto: ConvertGastoToUsdService
    reports: GastoReportService
    catalogs: GetCatalogsService
    recent_events: GetRecentEventsService

    def close(self) -> None:
        self.events.shutdown()
        self.engine.dispose()


def build_container(settings: Settings) -> Container:
    # Adaptadores de salida
    engine = build_engine(settings.database_url)
    sessions = build_session_factory(engine)
    users = UserPersistenceAdapter(sessions)
    gastos = GastoPersistenceAdapter(sessions)
    hasher = BcryptPasswordHasherAdapter(rounds=settings.bcrypt_rounds)
    tokens = JwtTokenProviderAdapter(settings.jwt_secret, settings.jwt_issuer, settings.jwt_expires_minutes)
    cache = InMemoryCacheAdapter()
    events = InMemoryEventPublisherAdapter(asynchronous=settings.events_async)
    trm = TrmRestAdapter(TrmConfig(url=settings.trm_url, enabled=settings.trm_enabled))
    if settings.email_gateway_url and settings.email_gateway_key:
        email = HttpsGatewayEmailSenderAdapter(settings.email_gateway_url, settings.email_gateway_key)
    else:
        email = LoggingEmailSenderAdapter()

    # Suscriptores de eventos
    events.subscribe(UserCreated, WelcomeEmailHandler(email, settings.app_name))

    # Servicios de aplicación (cada uno recibe solo los puertos que usa)
    support = UserAccountSupport(users, users, hasher)
    owners = GastoOwnerResolver(users)

    return Container(
        settings=settings,
        engine=engine,
        users=users,
        gastos=gastos,
        events=events,
        account_support=support,
        login=LoginService(users, users, hasher, tokens),
        authenticate=AuthenticateService(tokens, users),
        register_user=RegisterUserService(support, users, events),
        get_profile=GetProfileService(users),
        update_profile=UpdateProfileService(support, users, users, events),
        create_user=CreateUserService(support, users, events),
        get_user_by_id=GetUserByIdService(users),
        get_all_users=GetAllUsersService(users),
        update_user=UpdateUserService(support, users, users, users, events),
        delete_user=DeleteUserService(users, users, users, gastos, events),
        create_gasto=CreateGastoService(gastos, owners, cache, events),
        get_gasto_by_id=GetGastoByIdService(gastos),
        get_all_gastos=GetAllGastosService(gastos),
        update_gasto=UpdateGastoService(gastos, gastos, owners, cache, events),
        delete_gasto=DeleteGastoService(gastos, gastos, cache, events),
        convert_gasto=ConvertGastoToUsdService(gastos, trm, cache),
        reports=GastoReportService(gastos, users, cache),
        catalogs=GetCatalogsService(),
        recent_events=GetRecentEventsService(events),
    )
