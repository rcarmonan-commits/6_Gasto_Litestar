"""Punto de arranque de la aplicación Litestar.

`create_app` arma la aplicación a partir de la configuración: el contenedor de
dependencias, los controladores, la seguridad, los errores y Swagger. Uvicorn la carga
como fábrica: `uvicorn app.main:create_app --factory`.
"""

import logging

from litestar import Litestar
from litestar.config.cors import CORSConfig
from litestar.datastructures import State
from litestar.di import Provide
from litestar.middleware import DefineMiddleware
from litestar.plugins.pydantic import PydanticPlugin

from app.config.bootstrap import bootstrap
from app.config.container import Container, build_container
from app.config.settings import Settings, load_env_file
from app.entrypoints.rest.v1.controllers.auth_controller import AuthController
from app.entrypoints.rest.v1.controllers.gasto_controller import GastoController
from app.entrypoints.rest.v1.controllers.report_controller import ReportController
from app.entrypoints.rest.v1.controllers.system_controllers import (
    CatalogController,
    EventController,
    HealthController,
)
from app.entrypoints.rest.v1.controllers.user_controller import UserController
from app.entrypoints.rest.v1.errors.exception_handlers import EXCEPTION_HANDLERS
from app.entrypoints.rest.v1.security.jwt_auth_middleware import JwtAuthMiddleware
from app.entrypoints.rest.v1.security.login_rate_limiter import LoginRateLimiter
from app.entrypoints.rest.v1.security.security_headers import security_headers_middleware_factory
from app.entrypoints.rest.v1.swagger.openapi_config import build_openapi_config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
log = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> Litestar:
    if settings is None:
        load_env_file()
        settings = Settings.from_env()
    container = build_container(settings)

    def on_startup(app: Litestar) -> None:
        bootstrap(container)
        log.info("API lista en modo %s con motor %s", settings.env, container.engine.dialect.name)

    def on_shutdown(app: Litestar) -> None:
        container.close()

    def provide_container(state: State) -> Container:
        return state.container

    return Litestar(
        route_handlers=[
            AuthController,
            UserController,
            GastoController,
            ReportController,
            CatalogController,
            EventController,
            HealthController,
        ],
        dependencies={"container": Provide(provide_container, sync_to_thread=False)},
        state=State(
            {
                "container": container,
                "login_limiter": LoginRateLimiter(
                    settings.login_max_attempts, settings.login_window_minutes * 60
                ),
            }
        ),
        middleware=[
            security_headers_middleware_factory(hsts=settings.is_production),
            # Swagger y su esquema son públicos; el resto se marca ruta por ruta.
            DefineMiddleware(JwtAuthMiddleware, exclude=["^/docs", "^/schema"]),
        ],
        cors_config=CORSConfig(
            allow_origins=list(settings.cors_origins),
            allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type"],
            expose_headers=["Content-Disposition", "Retry-After"],
        ),
        exception_handlers=EXCEPTION_HANDLERS,
        openapi_config=build_openapi_config(settings.app_name, settings.version),
        plugins=[PydanticPlugin(prefer_alias=True)],
        request_max_body_size=1_048_576,  # 1 MB: un gasto no pesa más que eso
        on_startup=[on_startup],
        on_shutdown=[on_shutdown],
        debug=False,
    )
