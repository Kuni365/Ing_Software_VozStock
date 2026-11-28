from datetime import datetime
from decimal import Decimal

from sqlalchemy import CHAR, CheckConstraint, DateTime, ForeignKey, Identity, Index, Numeric, String
from sqlalchemy import false, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db


class Almacen(db.Model):
    __tablename__ = "almacen"

    id_almacen: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))


    def consultar_stock(self, existencias) -> Decimal:
        stock = existencias.get(self.id_almacen)
        return stock.cantidad if stock is not None else Decimal(0)


class Stock(db.Model):
    __tablename__ = "stock"
    __table_args__ = (
        CheckConstraint("cantidad >= 0", name="ck_stock_cantidad"),
        Index("ix_stock_almacen", "id_almacen"),
    )

    id_material: Mapped[int] = mapped_column(
        ForeignKey("material.id_material", ondelete="RESTRICT"), primary_key=True
    )
    id_almacen: Mapped[int] = mapped_column(
        ForeignKey("almacen.id_almacen", ondelete="RESTRICT"), primary_key=True
    )
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    costo_unitario: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))


    def aumentar(self, cantidad: Decimal):
        self.cantidad += cantidad

    def disminuir(self, cantidad: Decimal):
        self.cantidad -= cantidad

    def calcular_valor(self) -> Decimal:
        return self.cantidad * (self.costo_unitario or Decimal(0))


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
        Index("ix_movimiento_material_fecha", "id_material", "fecha_hora"),
        Index("ix_movimiento_almacen", "id_almacen"),
    )

    id_movimiento: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    tipo: Mapped[str] = mapped_column(String(10))
    fecha_hora: Mapped[datetime] = mapped_column(DateTime(), server_default=func.now())
    cantidad: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    cantidad_base: Mapped[Decimal] = mapped_column(Numeric(12, 4))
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

    @classmethod
    def registrar(cls, *, cantidad_base: Decimal, **datos):
        """Prepara el registro que MovimientoService guarda en la transacción."""
        return cls(cantidad_base=cantidad_base.quantize(Decimal("0.0001")), **datos)

    @property
    def codigo(self) -> str:
        prefijo = "ING" if self.tipo == "INGRESO" else "SAL"
        return f"{prefijo}-{self.id_movimiento:06d}"


class Ingreso(db.Model):
    __tablename__ = "ingreso"
    __table_args__ = (Index("ix_ingreso_proveedor_factura", "id_proveedor", "nro_factura"),)

    # La clave se toma del movimiento al que pertenece el ingreso.
    id_movimiento: Mapped[int] = mapped_column(
        ForeignKey("movimiento.id_movimiento", ondelete="RESTRICT"), primary_key=True
    )
    id_proveedor: Mapped[int | None] = mapped_column(
        ForeignKey("proveedor.id_proveedor", ondelete="RESTRICT")
    )
    costo_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    nro_factura: Mapped[str | None] = mapped_column(String(20))
    movimiento: Mapped[Movimiento] = relationship()

    def calcular_costo_total(self) -> Decimal:
        return self.movimiento.cantidad * self.costo_unitario


class Salida(db.Model):
    __tablename__ = "salida"

    id_movimiento: Mapped[int] = mapped_column(
        ForeignKey("movimiento.id_movimiento", ondelete="RESTRICT"), primary_key=True
    )
    id_frente: Mapped[int | None] = mapped_column(
        ForeignKey("frente_obra.id_frente", ondelete="RESTRICT")
    )
    motivo: Mapped[str | None] = mapped_column(String(150))
    solicitante: Mapped[str] = mapped_column(String(100))
    movimiento: Mapped[Movimiento] = relationship()

    def validar_stock(self, cantidad_disponible: Decimal) -> bool:
        return self.movimiento.cantidad_base <= cantidad_disponible
