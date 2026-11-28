"""Añade las restricciones y extensiones para el catálogo maestro."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "frente_obra",
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_unique_constraint(
        "uq_conversion_unidad_material_origen",
        "conversion_unidad",
        ["id_material", "id_unidad_origen"],
    )
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")


def downgrade():
    op.drop_constraint(
        "uq_conversion_unidad_material_origen", "conversion_unidad", type_="unique"
    )
    op.drop_column("frente_obra", "activo")
    # Las extensiones son compartidas por toda la base y pueden existir desde antes.
