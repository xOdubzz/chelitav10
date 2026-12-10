"""Esquema inicial: rutas, usuarios, unidades y ubicaciones PostGIS.

Revision ID: 0001
Revises:
Create Date: 2026-11-29
"""

from typing import Sequence, Union

import geoalchemy2  # noqa: F401  (registra el tipo Geometry en SQLAlchemy)
import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    op.create_table(
        "rutas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(120), nullable=False, unique=True),
    )
    op.create_index("ix_rutas_nombre", "rutas", ["nombre"], unique=True)

    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("rol", sa.String(20), nullable=False, default="checador"),
        sa.Column("ruta_id", sa.Integer(), nullable=True),
        sa.CheckConstraint("ruta_id IS NOT NULL OR rol <> 'checador'", name="ck_usuario_ruta_checador"),
        sa.ForeignKeyConstraint(["ruta_id"], ["rutas.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_usuarios_email", "usuarios", ["email"], unique=True)

    op.create_table(
        "unidades",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("numero", sa.String(80), nullable=False),
        sa.Column("imei", sa.String(15), nullable=False, unique=True),
        sa.Column("ruta_id", sa.Integer(), nullable=False),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.ForeignKeyConstraint(["ruta_id"], ["rutas.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_unidades_imei", "unidades", ["imei"], unique=True)
    op.create_index("ix_unidades_ruta_id", "unidades", ["ruta_id"])

    op.create_table(
        "ubicaciones",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("unidad_id", sa.Integer(), nullable=False),
        sa.Column("geom", geoalchemy2.Geometry(geometry_type="POINT", srid=4326), nullable=False),
        sa.Column("velocidad", sa.Float(), nullable=False, server_default="0"),
        sa.Column("rumbo", sa.Float(), nullable=False, server_default="0"),
        sa.Column("ignicion", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "fecha_reporte",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("traccar_position_id", sa.BigInteger(), nullable=True, unique=True),
        sa.ForeignKeyConstraint(["unidad_id"], ["unidades.id"], ondelete="RESTRICT"),
    )
    op.create_index("ix_ubicaciones_unidad_id", "ubicaciones", ["unidad_id"])
    op.create_index("ix_ubicaciones_unidad_fecha", "ubicaciones", ["unidad_id", "fecha_reporte"])
    op.create_index(
        "ix_ubicaciones_traccar_position_id",
        "ubicaciones",
        ["traccar_position_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_table("ubicaciones")
    op.drop_table("unidades")
    op.drop_table("usuarios")
    op.drop_table("rutas")
