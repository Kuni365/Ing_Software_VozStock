from datetime import datetime
from decimal import Decimal

from sqlalchemy import CHAR, CheckConstraint, DateTime, ForeignKey, Identity, Numeric, String
from sqlalchemy import false, func, true
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db


class Almacen(db.Model):
    __tablename__ = "almacen"

    id_almacen: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))


class Stock(db.Model):
    __tablename__ = "stock"
    __table_args__ = (CheckConstraint("cantidad >= 0", name="ck_stock_cantidad"),)

    id_material: Mapped[int] = mapped_column(
        ForeignKey("material.id_material", ondelete="RESTRICT"), primary_key=True
    )
    id_almacen: Mapped[int] = mapped_column(
        ForeignKey("almacen.id_almacen", ondelete="RESTRICT"), primary_key=True
    )
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    costo_unitario: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))


class Proveedor(db.Model):
    __tablename__ = "proveedor"

    id_proveedor: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    ruc: Mapped[str] = mapped_column(CHAR(11), unique=True)
    razon_social: Mapped[str] = mapped_column(String(150))


class FrenteObra(db.Model):
    __tablename__ = "frente_obra"

    id_frente: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    activo: Mapped[bool] = mapped_column(server_default=true())


class Movimiento(db.Model):
    __tablename__ = "movimiento"
    __table_args__ = (
        CheckConstraint("tipo IN ('INGRESO', 'SALIDA')", name="ck_movimiento_tipo"),
        CheckConstraint("cantidad > 0", name="ck_movimiento_cantidad"),
    )

    id_movimiento: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    tipo: Mapped[str] = mapped_column(String(10))
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(), server_default=func.now())
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    unidad: Mapped[str] = mapped_column(String(20))
    anulado: Mapped[bool] = mapped_column(server_default=false())
    id_material: Mapped[int | None] = mapped_column(
        ForeignKey("material.id_material", ondelete="RESTRICT")
    )
    id_almacen: Mapped[int | None] = mapped_column(
        ForeignKey("almacen.id_almacen", ondelete="RESTRICT")
    )
    id_usuario: Mapped[int | None] = mapped_column(
        ForeignKey("usuario.id_usuario", ondelete="RESTRICT")
    )


class Ingreso(db.Model):
    __tablename__ = "ingreso"

    # La clave se toma del movimiento al que pertenece el ingreso.
    id_movimiento: Mapped[int] = mapped_column(
        ForeignKey("movimiento.id_movimiento", ondelete="RESTRICT"), primary_key=True
    )
    id_proveedor: Mapped[int | None] = mapped_column(
        ForeignKey("proveedor.id_proveedor", ondelete="RESTRICT")
    )
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    nro_factura: Mapped[str | None] = mapped_column(String(20))


class Salida(db.Model):
    __tablename__ = "salida"

    id_movimiento: Mapped[int] = mapped_column(
        ForeignKey("movimiento.id_movimiento", ondelete="RESTRICT"), primary_key=True
    )
    id_frente: Mapped[int | None] = mapped_column(
        ForeignKey("frente_obra.id_frente", ondelete="RESTRICT")
    )
    motivo: Mapped[str | None] = mapped_column(String(150))
