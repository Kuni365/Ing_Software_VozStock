from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from ..schemas.catalogo import FrenteEditarSchema, FrenteFiltroSchema, FrenteRespuesta, FrenteSchema
from ..services.frente_service import FrenteService
from ..utils.api import leer_json, validar
from ..utils.seguridad import requiere_rol


frente_controller = Blueprint("frentes", __name__, url_prefix="/api/frentes")
frente_service = FrenteService()


@frente_controller.get("")
@jwt_required()
def listar():
    filtros = validar(FrenteFiltroSchema(), request.args)
    return FrenteRespuesta(many=True).dump(frente_service.listar(**filtros))


@frente_controller.post("")
@requiere_rol("ADMINISTRADOR")
def registrar():
    frente = frente_service.registrar(**leer_json(FrenteSchema()))
    return FrenteRespuesta().dump(frente), 201


@frente_controller.put("")
@frente_controller.put("/<int(min=1, max=2147483647):id_frente>")
@requiere_rol("ADMINISTRADOR")
def editar(**campos_ruta):
    frente = frente_service.editar(**leer_json(FrenteEditarSchema(), **campos_ruta))
    return FrenteRespuesta().dump(frente)


@frente_controller.patch("/<int(min=1, max=2147483647):id_frente>/desactivar")
@requiere_rol("ADMINISTRADOR")
def desactivar(id_frente):
    return FrenteRespuesta().dump(frente_service.desactivar(id_frente))


@frente_controller.delete("/<int(min=1, max=2147483647):id_frente>")
@requiere_rol("ADMINISTRADOR")
def eliminar(id_frente):
    frente_service.eliminar(id_frente)
    return "", 204
