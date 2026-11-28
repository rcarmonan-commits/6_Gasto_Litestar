"""Tabla de cuentas tal como vive en la base de datos."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.adapters.output.persistence.sql.mysql.config.database_config import TABLE_PREFIX, Base

# BIGINT en MySQL; en SQLite el autoincremento solo funciona con INTEGER.
ID_TYPE = BigInteger().with_variant(Integer(), "sqlite")


class UserEntity(Base):
    __tablename__ = f"{TABLE_PREFIX}usuarios"

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(100), nullable=False)
    rol: Mapped[str] = mapped_column(String(10), nullable=False)
    estado: Mapped[str] = mapped_column(String(10), nullable=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False)
