from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Identity, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db


class UnidadMedida(db.Model):
    __tablename__ = "unidad_medida"

    id_unidad: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(50), unique=True)


class Material(db.Model):
    __tablename__ = "material"
    __table_args__ = (Index("ix_material_categoria", "categoria"),)

    id_material: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    sku: Mapped[str] = mapped_column(String(30), unique=True)
    nombre: Mapped[str] = mapped_column(String(100))
    marca: Mapped[str | None] = mapped_column(String(60))
    categoria: Mapped[str | None] = mapped_column(String(60))
    stock_minimo: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    id_unidad_base: Mapped[int | None] = mapped_column(
        ForeignKey("unidad_medida.id_unidad", ondelete="RESTRICT")
    )
    id_usuario_registro: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id_usuario", ondelete="RESTRICT")
    )


class ConversionUnidad(db.Model):
    __tablename__ = "conversion_unidad"
    __table_args__ = (
        CheckConstraint("factor > 0", name="ck_conversion_unidad_factor"),
        UniqueConstraint(
            "id_material", "id_unidad_origen", name="uq_conversion_unidad_material_origen"
        ),
    )

    id_conversion: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_material: Mapped[int | None] = mapped_column(
        ForeignKey("material.id_material", ondelete="RESTRICT")
    )
    id_unidad_origen: Mapped[int | None] = mapped_column(
        ForeignKey("unidad_medida.id_unidad", ondelete="RESTRICT")
    )
    factor: Mapped[Decimal] = mapped_column(Numeric(12, 4))

    def convertir(self, cantidad: Decimal) -> Decimal:
        return cantidad * self.factor
