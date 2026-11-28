from contextlib import contextmanager

from sqlalchemy import func, select

from ..extensions import db
from ..models import Ingreso, Movimiento, Salida


PREFIJO_DEMO = "VZDEMO-"


@contextmanager
def bloqueo_demo():
    with db.engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conexion:
        conexion.execute(select(func.pg_advisory_lock(104, 4001)))
        try:
            yield
        finally:
            conexion.execute(select(func.pg_advisory_unlock(104, 4001)))


def movimientos_demo(id_usuario):
    ingresos = select(Ingreso.nro_factura).join(Ingreso.movimiento).where(
        Movimiento.id_usuario == id_usuario, Ingreso.nro_factura.startswith(PREFIJO_DEMO)
    )
    salidas = select(Salida.motivo).join(Salida.movimiento).where(
        Movimiento.id_usuario == id_usuario, Salida.motivo.startswith(PREFIJO_DEMO)
    )
    return {texto.split(maxsplit=1)[0] for texto in db.session.scalars(ingresos.union_all(salidas))}
