"""Configuración leída de variables de entorno.

La misma imagen corre en el equipo, en Docker y en cualquier nube: lo único que cambia
entre un sitio y otro son estas variables. Nada sensible está escrito en el código.
"""

import logging
import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from app.adapters.output.rest.datos_gov_trm.config.trm_config import DEFAULT_TRM_URL

log = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_VERSION = "1.0.0"


class ConfigurationError(RuntimeError):
    pass


def _bool(value: str | None, default: bool) -> bool:
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "si", "sí", "on"}


def _int(env: Mapping[str, str], key: str, default: int) -> int:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigurationError(f"{key} debe ser un número entero, llegó {raw!r}") from exc


def load_env_file(path: Path = PROJECT_ROOT / ".env") -> None:
    """Carga un archivo .env si existe, sin pisar variables que ya estén definidas.

    Así se trabaja en local sin exportar nada a mano; en la nube el archivo no existe y
    mandan las variables del panel.
    """
    if not path.is_file():
        return
    for linea in path.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        clave, valor = clave.strip(), valor.strip().strip('"').strip("'")
        os.environ.setdefault(clave, valor)


@dataclass(frozen=True)
class Settings:
    env: str = "local"
    app_name: str = "API de Gastos - Ejercicio 6"
    version: str = APP_VERSION
    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'data' / 'gastos.db').as_posix()}"
    jwt_secret: str = field(default="", repr=False)
    jwt_issuer: str = "gastos-litestar"
    jwt_expires_minutes: int = 60
    bcrypt_rounds: int = 12
    admin_username: str | None = None
    admin_email: str | None = None
    admin_name: str = "Administrador"
    admin_password: str | None = field(default=None, repr=False)
    seed_demo: bool = False
    demo_password: str | None = field(default=None, repr=False)
    auto_migrate: bool = True
    cors_origins: tuple[str, ...] = ("*",)
    trust_proxy_headers: bool = False
    login_max_attempts: int = 5
    login_window_minutes: int = 15
    trm_url: str = DEFAULT_TRM_URL
    trm_enabled: bool = True
    email_gateway_url: str | None = None
    email_gateway_key: str | None = field(default=None, repr=False)
    events_async: bool = True

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if env is None else env
        app_env = env.get("APP_ENV", "local").strip().lower()
        default_db = cls.database_url

        secret = env.get("JWT_SECRET", "")
        if not secret:
            if app_env == "production":
                raise ConfigurationError(
                    "Falta JWT_SECRET. En producción es obligatorio y debe tener 32 bytes o más"
                )
            # En local se inventa uno por arranque: los tokens se invalidan al reiniciar,
            # y no queda ningún secreto escrito en el repositorio.
            secret = secrets.token_urlsafe(48)
            log.warning("JWT_SECRET no definido: se generó uno temporal para este arranque")

        database_url = env.get("DATABASE_URL", "").strip() or default_db
        if app_env == "production" and database_url.startswith("sqlite"):
            raise ConfigurationError("En producción DATABASE_URL debe apuntar a MySQL/MariaDB")

        origenes = tuple(o.strip() for o in env.get("CORS_ORIGINS", "*").split(",") if o.strip())

        return cls(
            env=app_env,
            database_url=database_url,
            jwt_secret=secret,
            jwt_issuer=env.get("JWT_ISSUER", "gastos-litestar"),
            jwt_expires_minutes=_int(env, "JWT_EXPIRES_MINUTES", 60),
            bcrypt_rounds=_int(env, "BCRYPT_ROUNDS", 12),
            admin_username=env.get("ADMIN_USERNAME") or None,
            admin_email=env.get("ADMIN_EMAIL") or None,
            admin_name=env.get("ADMIN_NAME") or "Administrador",
            admin_password=env.get("ADMIN_PASSWORD") or None,
            seed_demo=_bool(env.get("SEED_DEMO"), False),
            demo_password=env.get("DEMO_PASSWORD") or None,
            auto_migrate=_bool(env.get("AUTO_MIGRATE"), True),
            cors_origins=origenes or ("*",),
            trust_proxy_headers=_bool(env.get("TRUST_PROXY_HEADERS"), app_env == "production"),
            login_max_attempts=_int(env, "LOGIN_MAX_ATTEMPTS", 5),
            login_window_minutes=_int(env, "LOGIN_WINDOW_MINUTES", 15),
            trm_url=env.get("TRM_URL") or DEFAULT_TRM_URL,
            trm_enabled=_bool(env.get("TRM_ENABLED"), True),
            email_gateway_url=env.get("EMAIL_GATEWAY_URL") or None,
            email_gateway_key=env.get("EMAIL_GATEWAY_KEY") or None,
            events_async=_bool(env.get("EVENTS_ASYNC"), True),
        )
