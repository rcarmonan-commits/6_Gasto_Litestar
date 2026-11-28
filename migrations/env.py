"""Entorno de Alembic: conecta las migraciones con la misma configuración de la app."""

from alembic import context

from app.adapters.output.persistence.sql.mysql.config.database_config import (
    VERSION_TABLE,
    Base,
    build_engine,
)
from app.adapters.output.persistence.sql.mysql.entities import gasto_entity, user_entity  # noqa: F401
from app.config.settings import Settings, load_env_file

config = context.config


def _database_url() -> str:
    # Si la app ya pasó una URL (arranque automático o pruebas), esa manda.
    url = config.attributes.get("database_url")
    if url:
        return url
    load_env_file()
    return Settings.from_env().database_url


def run_migrations_offline() -> None:
    context.configure(
        url=_database_url(),
        target_metadata=Base.metadata,
        version_table=VERSION_TABLE,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = build_engine(_database_url())
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            # Tabla de versiones propia: la base compartida ya tiene la de otros proyectos.
            version_table=VERSION_TABLE,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
