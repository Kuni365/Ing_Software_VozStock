"""Guarda la cantidad base y el solicitante de movimientos manuales."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM movimiento) THEN
                RAISE EXCEPTION
                    'Hay movimientos previos. Se requiere recuperar su cantidad base y solicitante antes de aplicar 0003.';
            END IF;
        END;
        $$;
    """)
    op.add_column(
        "movimiento", sa.Column("cantidad_base", sa.Numeric(12, 4), nullable=False)
    )
    op.add_column("salida", sa.Column("solicitante", sa.String(100), nullable=False))
    op.create_index("ix_ingreso_proveedor_factura", "ingreso", ["id_proveedor", "nro_factura"])


def downgrade():
    op.drop_index("ix_ingreso_proveedor_factura", table_name="ingreso")
    op.drop_column("salida", "solicitante")
    op.drop_column("movimiento", "cantidad_base")
