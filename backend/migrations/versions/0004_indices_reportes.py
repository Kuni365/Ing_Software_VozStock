"""Añade los índices de consulta del Sprint 4."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

INDICES = (
    ("ix_movimiento_material_fecha", "movimiento", ["id_material", "fecha_hora"]),
    ("ix_movimiento_almacen", "movimiento", ["id_almacen"]),
    ("ix_stock_almacen", "stock", ["id_almacen"]),
    ("ix_material_categoria", "material", ["categoria"]),
)


def upgrade():
    for nombre, tabla, columnas in INDICES:
        op.create_index(nombre, tabla, columnas)


def downgrade():
    for nombre, tabla, _ in reversed(INDICES):
        op.drop_index(nombre, table_name=tabla)
