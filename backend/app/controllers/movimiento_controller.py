from flask import Blueprint, request
from flask_jwt_extended import current_user

from ..schemas.movimiento import IngresoSchema, SalidaSchema, StockFiltroSchema
from ..services.movimiento_service import MovimientoService
from ..utils.api import leer_json, validar
from ..utils.seguridad import requiere_rol


movimiento_controller = Blueprint("movimientos", __name__, url_prefix="/api")
movimiento_service = MovimientoService()
RUTA_MATERIAL = "/materiales/<int(min=1, max=2147483647):id_material>"
requiere_inventario = requiere_rol("ALMACENERO", "ADMINISTRADOR")


@movimiento_controller.post("/ingresos")
@requiere_inventario
def registrar_ingreso():
    datos = leer_json(IngresoSchema())
    return movimiento_service.registrar("INGRESO", current_user.id_usuario, **datos), 201


@movimiento_controller.post("/salidas")
@requiere_inventario
def registrar_salida():
    datos = leer_json(SalidaSchema())
    return movimiento_service.registrar("SALIDA", current_user.id_usuario, **datos), 201


@movimiento_controller.get("/movimientos/<int(min=1, max=2147483647):id_movimiento>")
@requiere_inventario
def detalle(id_movimiento):
    return movimiento_service.detalle(id_movimiento)


@movimiento_controller.get(RUTA_MATERIAL + "/stock")
@requiere_inventario
def stock(id_material):
    return movimiento_service.stock(id_material, **validar(StockFiltroSchema(), request.args))


@movimiento_controller.get(RUTA_MATERIAL + "/unidades")
@requiere_inventario
def unidades(id_material):
    return movimiento_service.unidades(id_material)
