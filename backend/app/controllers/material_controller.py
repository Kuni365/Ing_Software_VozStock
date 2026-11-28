from flask import Blueprint, current_app, request
from flask_jwt_extended import current_user, jwt_required

from ..schemas.catalogo import AlmacenRespuesta, ConversionIdSchema, ConversionRespuesta
from ..schemas.catalogo import ConversionSchema, ConvertirSchema, MaterialEditarSchema
from ..schemas.catalogo import MaterialFiltroSchema, MaterialRegistrarSchema, MaterialRespuesta
from ..schemas.catalogo import UnidadRespuesta
from ..services.conversion_unidad_service import ConversionUnidadService
from ..services.material_service import MaterialService
from ..utils.api import leer_json, validar
from ..utils.seguridad import requiere_rol


material_controller = Blueprint("materiales", __name__, url_prefix="/api")
conversion_service = ConversionUnidadService()
RUTA_MATERIAL = "/materiales/<int(min=1, max=2147483647):id_material>"


def servicio_material():
    return MaterialService(current_app.config["MATERIAL_SIMILITUD_UMBRAL"])


@material_controller.get("/materiales")
@jwt_required()
def listar():
    filtros = validar(MaterialFiltroSchema(), request.args)
    return MaterialRespuesta(many=True).dump(servicio_material().listar(**filtros))


@material_controller.post("/materiales")
@requiere_rol("ADMINISTRADOR", "ALMACENERO")
def registrar():
    datos = leer_json(MaterialRegistrarSchema())
    material = servicio_material().registrar(current_user.id_usuario, **datos)
    return MaterialRespuesta().dump(material), 201


@material_controller.put("/materiales")
@material_controller.put(RUTA_MATERIAL)
@requiere_rol("ADMINISTRADOR", "ALMACENERO")
def editar(**campos_ruta):
    datos = leer_json(MaterialEditarSchema(), **campos_ruta)
    return MaterialRespuesta().dump(servicio_material().editar(**datos))


@material_controller.get("/unidades")
@jwt_required()
def listar_unidades():
    return UnidadRespuesta(many=True).dump(servicio_material().listar_unidades())


@material_controller.get("/almacenes")
@jwt_required()
def listar_almacenes():
    return AlmacenRespuesta(many=True).dump(servicio_material().listar_almacenes())


@material_controller.get(RUTA_MATERIAL + "/conversiones")
@jwt_required()
def listar_conversiones(id_material):
    return ConversionRespuesta(many=True).dump(conversion_service.listar(id_material))


@material_controller.post(RUTA_MATERIAL + "/conversiones")
@requiere_rol("ADMINISTRADOR")
def registrar_conversion(id_material):
    datos = leer_json(ConversionSchema())
    conversion = conversion_service.registrar(id_material, **datos)
    return ConversionRespuesta().dump(conversion), 201


@material_controller.delete(RUTA_MATERIAL + "/conversiones")
@material_controller.delete(
    RUTA_MATERIAL + "/conversiones/<int(min=1, max=2147483647):id_conversion>"
)
@requiere_rol("ADMINISTRADOR")
def eliminar_conversion(id_material, **campos_ruta):
    conversion_service.eliminar(id_material, **leer_json(ConversionIdSchema(), **campos_ruta))
    return "", 204


@material_controller.get(RUTA_MATERIAL + "/convertir")
@jwt_required()
def convertir(id_material):
    datos = validar(ConvertirSchema(), request.args)
    cantidad_base = conversion_service.convertir(id_material, **datos)
    return {"cantidad_base": format(cantidad_base.normalize(), "f")}
