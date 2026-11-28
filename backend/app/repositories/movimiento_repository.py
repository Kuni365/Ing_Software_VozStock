from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.dialects.postgresql import insert

from ..extensions import db
from ..models import ConversionUnidad, FrenteObra, Ingreso, Material, Movimiento, Stock, UnidadMedida


def material_compartido(id_material):
    consulta = select(Material).where(Material.id_material == id_material)
    return db.session.scalar(consulta.with_for_update(read=True))


def frente_compartido(id_frente):
    consulta = select(FrenteObra).where(FrenteObra.id_frente == id_frente)
    return db.session.scalar(consulta.with_for_update(read=True))


def conversiones(id_material, *, bloquear=False):
    consulta = (
        select(UnidadMedida, ConversionUnidad.factor)
        .join(ConversionUnidad, ConversionUnidad.id_unidad_origen == UnidadMedida.id_unidad)
        .where(ConversionUnidad.id_material == id_material)
        .order_by(UnidadMedida.nombre, UnidadMedida.id_unidad)
    )
    if bloquear:
        consulta = consulta.with_for_update(read=True, of=ConversionUnidad)
    return db.session.execute(consulta).all()


def stock(id_material, id_almacen, *, bloquear=False):
    consulta = select(Stock).where(
        Stock.id_material == id_material, Stock.id_almacen == id_almacen
    )
    if bloquear:
        consulta = consulta.with_for_update()
    return db.session.scalar(consulta)


def asegurar_stock(id_material, id_almacen):
    db.session.execute(
        insert(Stock).values(id_material=id_material, id_almacen=id_almacen, cantidad=Decimal(0))
        .on_conflict_do_nothing(index_elements=[Stock.id_material, Stock.id_almacen])
    )


def factura_registrada(id_proveedor, nro_factura):
    consulta = select(Ingreso.id_movimiento).where(
        Ingreso.id_proveedor == id_proveedor, Ingreso.nro_factura == nro_factura
    )
    return db.session.scalar(select(consulta.exists()))


def saldo_resultante(movimiento):
    # El ID se genera con la fila de stock bloqueada. Para el mismo producto y
    # almacén, los ID posteriores corresponden a operaciones aplicadas después.
    posteriores = (
        select(func.coalesce(func.sum(case(
            (Movimiento.tipo == "INGRESO", Movimiento.cantidad_base),
            else_=-Movimiento.cantidad_base,
        )), 0))
        .where(
            Movimiento.id_material == movimiento.id_material,
            Movimiento.id_almacen == movimiento.id_almacen,
            Movimiento.id_movimiento > movimiento.id_movimiento,
            Movimiento.anulado.is_(False),
        )
        .scalar_subquery()
    )
    return db.session.scalar(select(Stock.cantidad - posteriores).where(
        Stock.id_material == movimiento.id_material, Stock.id_almacen == movimiento.id_almacen
    ))
