"""Configuración de la conexión a la base de datos.

El motor de producción es MySQL/MariaDB (Alwaysdata). El mismo adaptador funciona con
SQLite para trabajar sin Docker y sin servidor: SQLAlchemy traduce el SQL de cada uno.
"""

from pathlib import Path

from sqlalchemy import Engine, MetaData, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# La base de Alwaysdata se comparte con los ejercicios anteriores (tablas `usuarios`,
# `gastos`, `users`...). El prefijo evita cualquier choque de nombres con ellas.
TABLE_PREFIX = "ls_"
VERSION_TABLE = f"{TABLE_PREFIX}alembic_version"

# Nombres explícitos para índices y llaves: así una migración futura puede referirse a
# ellos sin adivinar el nombre que les puso cada motor.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def normalize_database_url(url: str) -> str:
    """Acepta mysql://... como lo entrega un panel de hosting y le pone el driver."""
    url = url.strip()
    if url.startswith("mysql://"):
        url = "mysql+pymysql://" + url[len("mysql://") :]
    if url.startswith("mariadb://"):
        url = "mysql+pymysql://" + url[len("mariadb://") :]
    parsed = make_url(url)
    if parsed.get_backend_name() == "mysql" and "charset" not in parsed.query:
        parsed = parsed.update_query_dict({"charset": "utf8mb4"})
    return parsed.render_as_string(hide_password=False)


def build_engine(url: str) -> Engine:
    url = normalize_database_url(url)
    if url.startswith("sqlite"):
        archivo = make_url(url).database
        if archivo and archivo != ":memory:":
            Path(archivo).parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(engine, "connect")
        def _activar_llaves_foraneas(conexion, _registro) -> None:  # noqa: ANN001
            # SQLite trae las llaves foráneas apagadas; sin esto no protegería nada.
            cursor = conexion.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine

    return create_engine(
        url,
        pool_pre_ping=True,  # descarta conexiones que el servidor cerró
        pool_recycle=280,  # Alwaysdata corta las conexiones inactivas; se renuevan antes
        pool_size=5,
        max_overflow=5,
    )


def build_session_factory(engine: Engine) -> sessionmaker:
    return sessionmaker(bind=engine, expire_on_commit=False)
