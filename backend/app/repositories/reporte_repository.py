from sqlalchemy import case, func, literal, select, true
from sqlalchemy.orm import aliased

from ..extensions import db
from ..models import FrenteObra, Ingreso, Material, Movimiento, Proveedor, Salida
from ..models import Stock, UnidadMedida, Usuario
from .catalogo_repository import consulta_materiales


def existencias(q="", categoria=""):
    consulta = (
        consulta_materiales(q, categoria)
        .add_columns(UnidadMedida.nombre, Stock)
        .outerjoin(UnidadMedida, UnidadMedida.id_unidad == Material.id_unidad_base)
        .outerjoin(Stock, Stock.id_material == Material.id_material)
        .order_by(Stock.id_almacen)
    )
    return db.session.execute(consulta)


def movimientos_kardex(id_material, id_almacen, desde, hasta):
    condiciones = [Movimiento.id_material == id_material, Movimiento.anulado.is_(False)]
    if id_almacen is not None:
        condiciones.append(Movimiento.id_almacen == id_almacen)

    if desde is not None:
        diferencia = case(
            (Movimiento.tipo == "INGRESO", Movimiento.cantidad_base),
            else_=-Movimiento.cantidad_base,
        )
        previo = select(
            func.coalesce(func.sum(diferencia), 0).label("saldo_previo"),
            func.count().label("movimientos_previos"),
        ).where(*condiciones, Movimiento.fecha_hora < desde)
        condiciones = [*condiciones, Movimiento.fecha_hora >= desde]
    else:
        previo = select(literal(0).label("saldo_previo"), literal(0).label("movimientos_previos"))
    if hasta is not None:
        condiciones.append(Movimiento.fecha_hora < hasta)
    apertura = previo.cte("apertura")
    periodo = (
        select(
            Movimiento, Usuario.nombre.label("usuario"), Proveedor.razon_social.label("proveedor"),
            Ingreso.nro_factura.label("factura"), FrenteObra.nombre.label("frente"), Salida.solicitante,
        )
        .outerjoin(Usuario, Usuario.id_usuario == Movimiento.id_usuario)
        .outerjoin(Ingreso, Ingreso.id_movimiento == Movimiento.id_movimiento)
        .outerjoin(Proveedor, Proveedor.id_proveedor == Ingreso.id_proveedor)
        .outerjoin(Salida, Salida.id_movimiento == Movimiento.id_movimiento)
        .outerjoin(FrenteObra, FrenteObra.id_frente == Salida.id_frente)
        .where(*condiciones)
        .cte("periodo")
    )
    # La apertura y las filas comparten la misma lectura de PostgreSQL, incluso con un período vacío.
    return db.session.execute(
        select(
            aliased(Movimiento, periodo), periodo.c.usuario, periodo.c.proveedor, periodo.c.factura,
            periodo.c.frente, periodo.c.solicitante, apertura.c.saldo_previo, apertura.c.movimientos_previos,
        )
        .select_from(apertura.outerjoin(periodo, true()))
        .order_by(periodo.c.fecha_hora, periodo.c.id_movimiento)
    )
