"""Lo que pasa al arrancar: migrar la base, asegurar el administrador y sembrar la demo.

Todo es idempotente: arrancar diez veces deja el mismo resultado que arrancar una.
"""

import logging
from datetime import timedelta
from decimal import Decimal

from alembic import command
from alembic.config import Config

from app.common.helpers.clock import today_in_colombia
from app.config.container import Container
from app.config.settings import PROJECT_ROOT, Settings
from app.domain.constants.iva_rate import IvaRate
from app.domain.constants.user_role import UserRole
from app.domain.constants.user_status import UserStatus
from app.domain.models.gasto import Gasto, GastoAmounts
from app.domain.models.gasto_search_criteria import GastoSearchCriteria, PageRequest
from app.domain.value_objects.gasto_date import GastoDate
from app.domain.value_objects.gasto_description import GastoDescription
from app.domain.value_objects.gasto_place import GastoPlace
from app.domain.value_objects.username import Username

log = logging.getLogger(__name__)


def run_migrations(database_url: str) -> None:
    """Aplica las migraciones pendientes con Alembic: la misma vía en los tres modos."""
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(PROJECT_ROOT / "migrations"))
    config.attributes["database_url"] = database_url
    command.upgrade(config, "head")


def ensure_admin(container: Container, settings: Settings) -> None:
    """Crea el administrador de arranque si no existe.

    Sus datos llegan por variables de entorno (ADMIN_USERNAME, ADMIN_EMAIL,
    ADMIN_PASSWORD): la contraseña no aparece en el código, ni en el repositorio, ni en
    los logs. Si la cuenta ya existe, no se le cambia la contraseña.
    """
    if not (settings.admin_username and settings.admin_password and settings.admin_email):
        log.info("Sin ADMIN_USERNAME/ADMIN_EMAIL/ADMIN_PASSWORD: no se crea administrador de arranque")
        return
    if container.users.find_by_username(settings.admin_username.strip().lower()):
        log.info("Administrador de arranque ya existe: %s", settings.admin_username)
        return
    admin = container.account_support.build_new_user(
        username=settings.admin_username,
        name=settings.admin_name,
        email=settings.admin_email,
        password=settings.admin_password,
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
    )
    container.users.save(admin)
    log.info("Administrador de arranque creado: %s", admin.username.value)


# Cuentas y gastos de demostración: dan contenido a los listados y a los reportes.
_DEMO_CUENTAS = (
    ("maria.demo", "María Fernanda Ruiz", "maria.demo@ejemplo.com", UserRole.MEMBER),
    ("carlos.demo", "Carlos Andrés Pérez", "carlos.demo@ejemplo.com", UserRole.MEMBER),
    ("revisor.demo", "Laura Revisora", "revisor.demo@ejemplo.com", UserRole.REVIEWER),
)
_DEMO_GASTOS = (
    # (dueño, días atrás, base, tarifa, lugar, descripción)
    ("maria.demo", 3, "250000", IvaRate.GENERAL, "Papelería El Estudiante", "Resmas y tóner para la oficina"),
    ("maria.demo", 12, "84000", IvaRate.REDUCIDA, "Supermercado Olímpica Bocagrande", "Cafetería del equipo"),
    ("maria.demo", 40, "1200000", IvaRate.GENERAL, "Alkosto Cartagena", "Monitor para el puesto de trabajo"),
    ("carlos.demo", 5, "60000", IvaRate.EXENTA, "Droguería La Rebaja", "Medicamentos del botiquín"),
    ("carlos.demo", 18, "350000", IvaRate.GENERAL, "Hotel Caribe", "Alojamiento visita a cliente"),
    ("carlos.demo", 47, "95000", IvaRate.REDUCIDA, "Restaurante La Cevichería", "Almuerzo de trabajo"),
    (
        "carlos.demo",
        75,
        "480000",
        IvaRate.GENERAL,
        "Ferretería El Constructor",
        "Herramientas de mantenimiento",
    ),
)


def seed_demo(container: Container, settings: Settings) -> None:
    if not settings.seed_demo:
        return
    if not settings.demo_password:
        log.warning("SEED_DEMO activo pero falta DEMO_PASSWORD: no se siembran datos de demostración")
        return
    if container.gastos.search(GastoSearchCriteria(), PageRequest(1, 1)).total > 0:
        return  # ya hay gastos: no se duplica nada

    for username, nombre, correo, rol in _DEMO_CUENTAS:
        if container.users.find_by_username(username) is None:
            container.users.save(
                container.account_support.build_new_user(
                    username=username,
                    name=nombre,
                    email=correo,
                    password=settings.demo_password,
                    role=rol,
                    status=UserStatus.ACTIVE,
                )
            )

    hoy = today_in_colombia()
    for dueno, dias, base, tarifa, lugar, descripcion in _DEMO_GASTOS:
        container.gastos.save(
            Gasto.register(
                fecha=GastoDate.of(hoy - timedelta(days=dias), today=hoy),
                importes=GastoAmounts.settle(valor_total_sin_iva=Decimal(base), tarifa_iva=tarifa),
                nombre_usuario=Username.of(dueno),
                lugar=GastoPlace.of(lugar),
                descripcion=GastoDescription.of(descripcion),
            )
        )
    log.info("Datos de demostración sembrados: %d cuentas, %d gastos", len(_DEMO_CUENTAS), len(_DEMO_GASTOS))


def bootstrap(container: Container) -> None:
    settings = container.settings
    if settings.auto_migrate:
        run_migrations(settings.database_url)
    ensure_admin(container, settings)
    seed_demo(container, settings)
