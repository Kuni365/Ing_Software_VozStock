from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from ..schemas.catalogo import BusquedaSchema, ProveedorEditarSchema, ProveedorIdSchema
from ..schemas.catalogo import ProveedorRespuesta, ProveedorSchema
from ..services.proveedor_service import ProveedorService
from ..utils.api import leer_json, validar
from ..utils.seguridad import requiere_rol


proveedor_controller = Blueprint("proveedores", __name__, url_prefix="/api/proveedores")
proveedor_service = ProveedorService()


@proveedor_controller.get("")
@jwt_required()
def listar():
    filtros = validar(BusquedaSchema(), request.args)
    return ProveedorRespuesta(many=True).dump(proveedor_service.listar(**filtros))


@proveedor_controller.post("")
@requiere_rol("ADMINISTRADOR")
def registrar():
    proveedor = proveedor_service.registrar(**leer_json(ProveedorSchema()))
    return ProveedorRespuesta().dump(proveedor), 201


@proveedor_controller.put("")
@proveedor_controller.put("/<int(min=1, max=2147483647):id_proveedor>")
@requiere_rol("ADMINISTRADOR")
def editar(**campos_ruta):
    datos = leer_json(ProveedorEditarSchema(), **campos_ruta)
    return ProveedorRespuesta().dump(proveedor_service.editar(**datos))


@proveedor_controller.delete("")
@proveedor_controller.delete("/<int(min=1, max=2147483647):id_proveedor>")
@requiere_rol("ADMINISTRADOR")
def eliminar(**campos_ruta):
    proveedor_service.eliminar(**leer_json(ProveedorIdSchema(), **campos_ruta))
    return "", 204
