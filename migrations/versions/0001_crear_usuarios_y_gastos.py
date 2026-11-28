"""Crear las tablas de cuentas y de gastos.

La migración solo CREA tablas propias (prefijo ls_). No toca ni borra nada de lo que
otros proyectos tengan en la misma base compartida de Alwaysdata.

Revision ID: 0001
Revises:
Create Date: 2026-11-28
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

ID_TYPE = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
MONEY = sa.Numeric(14, 2)


def upgrade() -> None:
    op.create_table(
        "ls_usuarios",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("username", sa.String(40), nullable=False),
        sa.Column("nombre", sa.String(100), nullable=False),
        sa.Column("email", sa.String(160), nullable=False),
        sa.Column("password_hash", sa.String(100), nullable=False),
        sa.Column("rol", sa.String(10), nullable=False),
        sa.Column("estado", sa.String(10), nullable=False),
        sa.Column("creado_en", sa.DateTime(), nullable=False),
        sa.Column("actualizado_en", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_ls_usuarios"),
        sa.UniqueConstraint("username", name="uq_ls_usuarios_username"),
        sa.UniqueConstraint("email", name="uq_ls_usuarios_email"),
        sa.CheckConstraint("rol IN ('ADMIN', 'MEMBER', 'REVIEWER')", name="ck_ls_usuarios_rol"),
        sa.CheckConstraint("estado IN ('ACTIVE', 'INACTIVE')", name="ck_ls_usuarios_estado"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_table(
        "ls_gastos",
        sa.Column("id", ID_TYPE, primary_key=True, autoincrement=True),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("valor_total_sin_iva", MONEY, nullable=False),
        sa.Column("iva_total", MONEY, nullable=False),
        sa.Column("valor_total_con_iva", MONEY, nullable=False),
        sa.Column("tarifa_iva", sa.String(10), nullable=True),
        sa.Column("nombre_usuario", sa.String(40), nullable=False),
        sa.Column("lugar", sa.String(120), nullable=False),
        sa.Column("descripcion", sa.String(500), nullable=True),
        sa.Column("creado_en", sa.DateTime(), nullable=False),
        sa.Column("actualizado_en", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_ls_gastos"),
        sa.ForeignKeyConstraint(
            ["nombre_usuario"],
            ["ls_usuarios.username"],
            name="fk_ls_gastos_nombre_usuario_ls_usuarios",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        # La regla del IVA también queda en la base, como última barrera.
        sa.CheckConstraint("valor_total_sin_iva > 0", name="ck_ls_gastos_base_positiva"),
        sa.CheckConstraint("iva_total >= 0", name="ck_ls_gastos_iva_no_negativo"),
        # Medio centavo de margen: SQLite guarda los decimales como flotantes.
        sa.CheckConstraint(
            "ABS(valor_total_con_iva - (valor_total_sin_iva + iva_total)) < 0.005",
            name="ck_ls_gastos_iva_cuadra",
        ),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
    )
    op.create_index("ix_ls_gastos_nombre_usuario_fecha", "ls_gastos", ["nombre_usuario", "fecha"])


def downgrade() -> None:
    # Solo se retiran las tablas propias de este proyecto. El índice no se borra aparte:
    # en MariaDB lo usa la llave foránea y el DROP fallaría; se va junto con la tabla.
    op.drop_table("ls_gastos")
    op.drop_table("ls_usuarios")
