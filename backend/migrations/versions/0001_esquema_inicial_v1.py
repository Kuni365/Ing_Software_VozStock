"""Crea el esquema relacional de VozStock V1.

Revision ID: 0001

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "almacen",
        sa.Column('id_almacen', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint('id_almacen'),
    )
    op.create_table(
        "frente_obra",
        sa.Column('id_frente', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint('id_frente'),
    )
    op.create_table(
        "proveedor",
        sa.Column('id_proveedor', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('ruc', sa.CHAR(length=11), nullable=False),
        sa.Column('razon_social', sa.String(length=150), nullable=False),
        sa.PrimaryKeyConstraint('id_proveedor'),
        sa.UniqueConstraint('ruc'),
    )
    op.create_table(
        "unidad_medida",
        sa.Column('id_unidad', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('nombre', sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint('id_unidad'),
        sa.UniqueConstraint('nombre'),
    )
    op.create_table(
        "usuario",
        sa.Column('id_usuario', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.Column('correo', sa.String(length=100), nullable=False),
        sa.Column('contrasena_hash', sa.String(length=255), nullable=False),
        sa.Column('rol', sa.String(length=30), nullable=False),
        sa.CheckConstraint(
            "rol IN ('ADMINISTRADOR', 'ALMACENERO', 'INGENIERO_RESIDENTE', 'GERENCIA')",
            name='ck_usuario_rol',
        ),
        sa.PrimaryKeyConstraint('id_usuario'),
        sa.UniqueConstraint('correo'),
    )
    op.create_table(
        "material",
        sa.Column('id_material', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('sku', sa.String(length=30), nullable=False),
        sa.Column('nombre', sa.String(length=100), nullable=False),
        sa.Column('marca', sa.String(length=60), nullable=True),
        sa.Column('categoria', sa.String(length=60), nullable=True),
        sa.Column('stock_minimo', sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column('id_unidad_base', sa.Integer(), nullable=True),
        sa.Column('id_usuario_registro', sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(['id_unidad_base'], ['unidad_medida.id_unidad'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['id_usuario_registro'], ['usuario.id_usuario'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id_material'),
        sa.UniqueConstraint('sku'),
    )
    op.create_table(
        "conversion_unidad",
        sa.Column('id_conversion', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('id_material', sa.Integer(), nullable=True),
        sa.Column('id_unidad_origen', sa.Integer(), nullable=True),
        sa.Column('factor', sa.Numeric(precision=12, scale=4), nullable=False),
        sa.CheckConstraint('factor > 0', name='ck_conversion_unidad_factor'),
        sa.ForeignKeyConstraint(['id_material'], ['material.id_material'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['id_unidad_origen'], ['unidad_medida.id_unidad'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id_conversion'),
    )
    op.create_table(
        "movimiento",
        sa.Column('id_movimiento', sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column('tipo', sa.String(length=10), nullable=False),
        sa.Column('fecha_hora', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('cantidad', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('unidad', sa.String(length=20), nullable=False),
        sa.Column('anulado', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('id_material', sa.Integer(), nullable=True),
        sa.Column('id_almacen', sa.Integer(), nullable=True),
        sa.Column('id_usuario', sa.Integer(), nullable=True),
        sa.CheckConstraint("tipo IN ('INGRESO', 'SALIDA')", name='ck_movimiento_tipo'),
        sa.CheckConstraint('cantidad > 0', name='ck_movimiento_cantidad'),
        sa.ForeignKeyConstraint(['id_almacen'], ['almacen.id_almacen'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['id_material'], ['material.id_material'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['id_usuario'], ['usuario.id_usuario'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id_movimiento'),
    )
    op.create_table(
        "stock",
        sa.Column('id_material', sa.Integer(), nullable=False),
        sa.Column('id_almacen', sa.Integer(), nullable=False),
        sa.Column('cantidad', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('costo_unitario', sa.Numeric(precision=12, scale=2), nullable=True),
        sa.CheckConstraint('cantidad >= 0', name='ck_stock_cantidad'),
        sa.ForeignKeyConstraint(['id_almacen'], ['almacen.id_almacen'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['id_material'], ['material.id_material'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id_material', 'id_almacen'),
    )
    op.create_table(
        "ingreso",
        sa.Column('id_movimiento', sa.Integer(), nullable=False),
        sa.Column('id_proveedor', sa.Integer(), nullable=True),
        sa.Column('costo_unitario', sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column('nro_factura', sa.String(length=20), nullable=True),
        sa.ForeignKeyConstraint(['id_movimiento'], ['movimiento.id_movimiento'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['id_proveedor'], ['proveedor.id_proveedor'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id_movimiento'),
    )
    op.create_table(
        "salida",
        sa.Column('id_movimiento', sa.Integer(), nullable=False),
        sa.Column('id_frente', sa.Integer(), nullable=True),
        sa.Column('motivo', sa.String(length=150), nullable=True),
        sa.ForeignKeyConstraint(['id_frente'], ['frente_obra.id_frente'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['id_movimiento'], ['movimiento.id_movimiento'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id_movimiento'),
    )


def downgrade():
    op.drop_table('salida')
    op.drop_table('ingreso')
    op.drop_table('stock')
    op.drop_table('movimiento')
    op.drop_table('conversion_unidad')
    op.drop_table('material')
    op.drop_table('usuario')
    op.drop_table('unidad_medida')
    op.drop_table('proveedor')
    op.drop_table('frente_obra')
    op.drop_table('almacen')
