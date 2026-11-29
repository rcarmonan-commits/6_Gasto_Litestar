"""Tabla de gastos tal como vive en la base de datos."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.adapters.output.persistence.sql.mysql.config.database_config import TABLE_PREFIX, Base
from app.adapters.output.persistence.sql.mysql.entities.user_entity import ID_TYPE

MONEY = Numeric(14, 2)


class GastoEntity(Base):
    __tablename__ = f"{TABLE_PREFIX}gastos"
    __table_args__ = (Index("ix_ls_gastos_nombre_usuario_fecha", "nombre_usuario", "fecha"),)

    id: Mapped[int] = mapped_column(ID_TYPE, primary_key=True, autoincrement=True)
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    valor_total_sin_iva: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    iva_total: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    valor_total_con_iva: Mapped[Decimal] = mapped_column(MONEY, nullable=False)
    tarifa_iva: Mapped[str | None] = mapped_column(String(10), nullable=True)
    # La relación del caso: todo gasto pertenece a una cuenta que existe. La llave
    # apunta al username, que es inmutable, y RESTRICT impide borrar una cuenta con gastos.
    nombre_usuario: Mapped[str] = mapped_column(
        String(40),
        ForeignKey(f"{TABLE_PREFIX}usuarios.username", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    lugar: Mapped[str] = mapped_column(String(120), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(DateTime, nullable=False)
